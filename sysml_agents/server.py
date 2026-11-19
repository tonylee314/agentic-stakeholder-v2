"""Web server: upload -> background pipeline -> live progress (SSE) -> result.

    POST /api/analyze          multipart file, or form field `example`
    GET  /api/jobs/{id}/events Server-Sent Events: parsed, pillar_*, synth_*, done, error
    GET  /api/results/{key}    final.json for a finished analysis
    POST /api/explain          on-demand stakeholder explanation (cached)
    POST /api/report           the per-role Final Report (JSON plus its Markdown)
    POST /api/report/docx      the same report as a Word file (optional figure PNGs in the body)
    GET  /api/examples         the example models: [{file, label}]
    GET  /api/diagrams/{key}              the diagram catalog of a saved analysis (grouped by type)
    GET  /api/diagrams/{key}/{diagram_id} one diagram spec; the id is URL-encoded (`ibd:factoryContext`)
    GET  /api/health           endpoint check
"""
from __future__ import annotations

import asyncio
import base64
import binascii
import json
import os
import re
import time
import uuid

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config import ROOT
from .diagrams import build_diagram, list_diagrams
from .parser import parse_sysml
from .pipeline import load_final, make_llm, make_validator_llm, run_pipeline
from . import evalset
from .claims import check_claims, correct_answer
from .personas import load_personas
from .quiz_explain import explain_wrong
from .report import ROLES, build_report
from .report_docx import DOCX_TYPE, PNG_SIGNATURE, build_docx
from .synthesizer import explain

WEB = os.path.join(os.path.dirname(__file__), "web")
EXAMPLES = os.path.join(ROOT, "examples")
EXAMPLE_LABELS = {"Fischertechnik.sysml": "Fischertechnik factory", "lawnmowerPackage.sysml": "Lawnmower",
                  "milk_frother.sysml": "Milk frother"}
MAX_UPLOAD = 2 * 1024 * 1024
MAX_DOCX_FIGURES = 12
MAX_FIGURE_BYTES = 5 * 1024 * 1024


class ExplainReq(BaseModel):
    key: str
    role: str = "se"
    level: str | None = None         # the experience level is gone; old clients still send it and it is ignored
    focus_id: str | None = None
    question: str | None = None


class CheckReq(BaseModel):
    key: str
    answer: str = Field("", max_length=6000)
    key_points: list[str] = Field(default_factory=list, max_length=8)


class ReportReq(BaseModel):
    key: str
    role: str


class DocxReq(BaseModel):
    key: str
    role: str
    figures: dict[str, str] | None = None       # figure kind -> "data:image/png;base64,..."


def decode_figures(figures) -> dict:
    """The PNG bytes of at most 12 figures from data URLs. A figure that is not a PNG data URL, is not valid base64 or
    is larger than 5 MB decoded is ignored."""
    out = {}
    for kind, url in list((figures or {}).items())[:MAX_DOCX_FIGURES]:
        if not isinstance(kind, str) or not isinstance(url, str):
            continue
        b64 = url.split(",", 1)[1] if url.startswith("data:") and "," in url else url
        if len(b64) > MAX_FIGURE_BYTES * 4 // 3 + 8:
            continue
        try:
            raw = base64.b64decode(b64, validate=True)
        except (binascii.Error, ValueError):
            continue
        if len(raw) <= MAX_FIGURE_BYTES and raw.startswith(PNG_SIGNATURE):
            out[kind] = raw
    return out


class QuizAnswer(BaseModel):
    item_id: str
    choice: str
    confidence: int | None = None    # no longer asked by the GUI; old clients may still send it
    seconds: float | None = None
    session: str | None = None


class QuizExplainReq(BaseModel):
    item_id: str
    choice: str


class Job:
    def __init__(self):
        self.events: list[dict] = []
        self.changed = asyncio.Event()
        self.done = False
        self.started = time.time()

    def emit(self, ev, data):
        self.events.append({"event": ev, "data": data, "t": round(time.time() - self.started, 2)})
        self.changed.set()


def create_app(cfg) -> FastAPI:
    app = FastAPI(title="SysML v2 Explainer")
    jobs: dict[str, Job] = {}
    client = make_llm(cfg)                  # one shared, cached client
    vclient, vcfg = make_validator_llm(cfg, client)
    indexes: dict[str, object] = {}
    quizzes: dict[str, list] = {}

    async def _run(job: Job, text: str, name: str):
        try:
            final = await run_pipeline(text, name, cfg, job.emit, client=client, vclient=vclient)
            job.emit("done", {"key": final["key"]})
        except Exception as e:              # noqa: BLE001 - reported to the GUI
            job.emit("error", {"message": str(e)})
        finally:
            job.done = True
            job.changed.set()

    @app.post("/api/analyze")
    async def analyze(file: UploadFile | None = File(None), example: str | None = Form(None)):
        if example:
            path = os.path.join(EXAMPLES, os.path.basename(example))
            if not os.path.isfile(path):
                raise HTTPException(404, "unknown example")
            with open(path, encoding="utf-8") as f:
                text, name = f.read(), os.path.basename(path)
        elif file is not None:
            raw = await file.read(MAX_UPLOAD + 1)
            if len(raw) > MAX_UPLOAD:
                raise HTTPException(413, "file larger than 2 MB")
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeDecodeError:
                raise HTTPException(400, "file is not UTF-8 text; upload the textual .sysml notation")
            name = os.path.basename(file.filename or "upload.sysml")
        else:
            raise HTTPException(400, "send a file or an example name")
        job_id = uuid.uuid4().hex[:12]
        jobs[job_id] = job = Job()
        job.emit("accepted", {"filename": name, "bytes": len(text)})
        asyncio.create_task(_run(job, text, name))
        return {"job_id": job_id}

    @app.get("/api/jobs/{job_id}/events")
    async def events(job_id: str):
        job = jobs.get(job_id)
        if not job:
            raise HTTPException(404, "unknown job")

        async def stream():
            i = 0
            while True:
                while i < len(job.events):
                    e = job.events[i]
                    i += 1
                    yield f"event: {e['event']}\ndata: {json.dumps({**e['data'], 't': e['t']})}\n\n"
                if job.done and i >= len(job.events):
                    return
                job.changed.clear()
                try:
                    await asyncio.wait_for(job.changed.wait(), timeout=15)
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        return StreamingResponse(stream(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @app.get("/api/results/{key}")
    async def result(key: str):
        final = load_final(cfg, key)
        if not final:
            raise HTTPException(404, "no result with that key")
        return JSONResponse(final)

    def _index(key, final):
        if key not in indexes:
            indexes[key] = parse_sysml(final["source"])
        return indexes[key]

    @app.post("/api/explain")
    async def do_explain(req: ExplainReq):
        final = load_final(cfg, req.key)
        if not final:
            raise HTTPException(404, "analyze the file first")
        index = await asyncio.to_thread(_index, req.key, final)      # parsing a big file must not block the loop
        try:
            out = await asyncio.to_thread(explain, client, cfg, index, final, req.role, req.focus_id,
                                          (req.question or "").strip()[:1000] or None)
        except RuntimeError as e:
            raise HTTPException(502, f"LLM call failed: {e}")
        out["fact_check_pending"] = bool(cfg.claim_check)     # the check runs after the answer is shown: POST /api/explain/check
        return out

    @app.post("/api/explain/check")
    async def do_explain_check(req: CheckReq):
        """The independent fact check of an answer, claim by claim, then an automatic correction when a claim is
        contradicted (`correction`: the new answer and what changed). Separate from /api/explain so the answer shows
        first. A failed check comes back as `error` in the result, never as an HTTP error."""
        final = load_final(cfg, req.key)
        if not final:
            raise HTTPException(404, "analyze the file first")
        index = await asyncio.to_thread(_index, req.key, final)
        kps = [k[:400] for k in req.key_points]
        fc = await asyncio.to_thread(check_claims, vclient, vcfg, index, req.answer, kps, cfg.seed + 31)
        fix = await asyncio.to_thread(correct_answer, client, cfg, index, req.answer, kps, fc.get("claims", []), cfg.seed + 37)
        if fix:                                               # contradicted claims were fixed: the GUI shows what changed
            fc["correction"] = fix
            for c in fc["claims"]:
                if c["verdict"] == "contradicted":
                    c["fixed"] = True
        return fc

    async def _report(key, role):
        final = load_final(cfg, key)
        if not final:
            raise HTTPException(404, "analyze the file first")
        if role not in ROLES:
            raise HTTPException(400, f"role must be one of {', '.join(ROLES)}")
        index = await asyncio.to_thread(_index, key, final)
        try:
            return final, await asyncio.to_thread(build_report, client, vclient, cfg, vcfg, index, final, role)
        except RuntimeError as e:
            raise HTTPException(502, f"LLM call failed: {e}")

    @app.post("/api/report")
    async def do_report(req: ReportReq):
        """The Final Report for one role (JSON with its Markdown). The text comes from the role's template and the
        parser facts; a failed model call leaves the report complete without notes and is noted under `checks`, so a
        502 is only a last resort."""
        return (await _report(req.key, req.role))[1]

    @app.post("/api/report/docx")
    async def do_report_docx(req: DocxReq):
        """The same report as a Word file. The figure PNGs come from the browser (it draws them); without them the
        file carries the captions only."""
        final, rep = await _report(req.key, req.role)
        data = await asyncio.to_thread(build_docx, rep, decode_figures(req.figures))
        stem = re.sub(r"[^A-Za-z0-9._-]+", "_", os.path.splitext(os.path.basename(final.get("filename") or "report"))[0]) or "report"
        return Response(data, media_type=DOCX_TYPE,
                        headers={"Content-Disposition": f'attachment; filename="{stem}_{req.role}.docx"'})

    def _quiz_items(key, final):
        if key not in quizzes:
            quizzes[key] = evalset.build_items(_index(key, final))
        return quizzes[key]

    @app.get("/api/quiz/{key}")
    def quiz_api(key: str, n: int = 5, offset: int = 0, category: str = "all"):
        """Multiple-choice questions built from the parser; the correct answers stay on the server."""
        final = load_final(cfg, key)
        if not final:
            raise HTTPException(404, "analyze the file first")
        index = _index(key, final)
        picked = evalset.select(_quiz_items(key, final), n=max(1, min(n, 20)), offset=max(0, offset), category=category)
        qs = [evalset.quiz_item(index, _quiz_items(key, final), it.id) for it in picked]
        return {"questions": [{k: q[k] for k in ("id", "question", "category", "kind", "options")} for q in qs],
                "total": len(_quiz_items(key, final))}

    @app.post("/api/quiz/{key}/answer")
    def quiz_answer(key: str, ans: QuizAnswer):
        final = load_final(cfg, key)
        if not final:
            raise HTTPException(404, "analyze the file first")
        q = evalset.quiz_item(_index(key, final), _quiz_items(key, final), ans.item_id)
        if q is None:
            raise HTTPException(404, "unknown question")
        correct = ans.choice == q["correct_key"]
        record = {"t": time.strftime("%Y-%m-%d %H:%M:%S"), "item": q["id"], "kind": q["kind"], "choice": ans.choice,
                  "correct": correct, "confidence": ans.confidence, "seconds": ans.seconds, "session": ans.session}
        path = os.path.join(cfg.results_dir, os.path.basename(key), "quiz.jsonl")
        with open(path, "a", encoding="utf-8") as f:       # study data for the understanding measures
            f.write(json.dumps(record) + "\n")
        return {"correct": correct, "correct_key": q["correct_key"], "correct_label": q["correct_label"],
                "evidence": q["evidence"], "line": q["line"], "source_line": q["source_line"],
                "choices": [{**c, "chosen": c["key"] == ans.choice} for c in q["choices"]]}

    @app.post("/api/quiz/{key}/explain")
    def quiz_explain(key: str, req: QuizExplainReq):
        """One optional model call, after a wrong answer: a short explanation that may only use the parser's evidence."""
        final = load_final(cfg, key)
        if not final:
            raise HTTPException(404, "analyze the file first")
        q = evalset.quiz_item(_index(key, final), _quiz_items(key, final), req.item_id)
        if q is None or req.choice not in {c["key"] for c in q["choices"]}:
            raise HTTPException(404, "unknown question or choice")
        try:
            return {"explanation": explain_wrong(client, cfg, _index(key, final), q, req.choice)}
        except RuntimeError as e:
            raise HTTPException(502, f"LLM call failed: {e}")

    @app.get("/api/personas")
    async def personas_api():
        """Audiences and starter questions for the guide; re-read on every call so edits to the
        .md files show up on a browser refresh."""
        return {"personas": [p.public() for p in load_personas().values()],
                "levels": []}      # the key stays so a UI that expects it does not break

    @app.get("/api/examples")
    async def examples():
        """The example models as {file, label}; the label is the landing button text."""
        return [{"file": f, "label": EXAMPLE_LABELS.get(f) or os.path.splitext(f)[0].replace("_", " ")}
                for f in sorted(os.listdir(EXAMPLES)) if f.endswith(".sysml")]

    def _diagram_index(key):
        final = load_final(cfg, key)
        if not final:
            raise HTTPException(404, "no result with that key")
        return _index(key, final)           # the saved source, parsed again on first use and kept in memory

    @app.get("/api/diagrams/{key}")
    async def diagrams_catalog(key: str):
        """The model's diagrams grouped by type (no model call, nothing added to final.json)."""
        index = await asyncio.to_thread(_diagram_index, key)
        return await asyncio.to_thread(list_diagrams, index)

    @app.get("/api/diagrams/{key}/{diagram_id:path}")
    async def diagram_spec(key: str, diagram_id: str):
        """One diagram: {frame, about, nodes, edges, legend}. `diagram_id` is an id from the catalog, URL-encoded."""
        index = await asyncio.to_thread(_diagram_index, key)
        spec = await asyncio.to_thread(build_diagram, index, diagram_id)
        if spec is None:
            raise HTTPException(404, "no diagram with that id")
        return spec

    @app.get("/api/health")
    async def health():
        if cfg.backend == "mock":
            return {"ok": True, "backend": "mock", "model": "mock", "validator": "mock",
                    "detail": "offline mock LLM"}
        if not cfg.api_key or "REPLACE" in cfg.api_key:
            return {"ok": False, "backend": cfg.backend, "model": cfg.model,
                    "validator": cfg.validator_model, "detail": "ARC_LLM_API_KEY missing in .env"}
        from frother.llm import check_endpoint
        msg = await asyncio.to_thread(check_endpoint, cfg)
        detail = msg[:200]
        ok = not msg.startswith("ERROR")
        if not cfg.validator_shares_endpoint():
            vmsg = await asyncio.to_thread(check_endpoint, cfg.for_validator())
            ok = ok and not vmsg.startswith("ERROR")
            detail += " | validator endpoint: " + vmsg[:200]
        return {"ok": ok, "backend": cfg.backend, "model": cfg.model, "validator": cfg.validator_model,
                "detail": detail}

    @app.get("/")
    async def index_page():
        return FileResponse(os.path.join(WEB, "index.html"))

    app.mount("/static", StaticFiles(directory=WEB), name="static")
    return app
