"""Rendering the Final Report (contract: docs/REPORT_SPEC.md sections 3.3, 5.1 to 5.4).

A role template (Jinja2, sandboxed, strict) renders Markdown with marker lines; `parse_report` turns that text into
sections and blocks, each block with its provenance. A template error comes back as `TemplateError` with the file
name and line, never as a crash.
"""
from __future__ import annotations

import os
import re
from collections import OrderedDict

from jinja2 import FileSystemLoader, StrictUndefined
from jinja2.exceptions import TemplateSyntaxError
from jinja2.sandbox import SandboxedEnvironment

TEMPLATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "report_templates")
TEMPLATE_FILES = {"pm": "pm.md.j2", "mechanical": "mechanical.md.j2", "se": "se.md.j2"}
_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]
_MARKER = re.compile(r'^<!--@(\w+)((?:\s+\w+="[^"]*")*)\s*-->$')
_ATTR = re.compile(r'(\w+)="([^"]*)"')


class TemplateError(Exception):
    """A template could not be rendered or its output could not be read."""

    def __init__(self, message, file="", line=None):
        super().__init__(message)
        self.message, self.file, self.line = message, file, line

    def __str__(self):
        where = f" in {self.file}" + (f", line {self.line}" if self.line else "") if self.file else ""
        return f"template error{where}: {self.message}"


# ---- text helpers (template globals and filters) --------------------------------------------------------------

def num(n) -> str:
    return _WORDS[n] if isinstance(n, int) and 0 <= n <= 10 else str(n)


def count(n, word, plural=None) -> str:
    return f"{num(n) if n else 'no'} {word if n == 1 else (plural or word + 's')}"


def words(n, singular, plural) -> str:
    return singular if n == 1 else plural


def of(k, n) -> str:
    return f"{k} of {n}"


def join_and(items, conj="and") -> str:
    items = [str(x) for x in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + f" {conj} " + items[-1] if items else ""


def cap(s) -> str:
    s = str(s)
    return s[:1].upper() + s[1:]


def sentence(s) -> str:
    s = str(s).strip()
    return s if not s or s[-1] in ".!?" else s + "."


def quote(s) -> str:
    return f"\u201c{s}\u201d"


def cell(s) -> str:
    return str(s).replace("|", "\\|").replace("\r", " ").replace("\n", " ")


def titlecase(s) -> str:
    """First letter of every word upper case, the rest untouched (so "UAV" and "OverTemp" keep their capitals)."""
    return re.sub(r"(?<![\w'])([a-z])", lambda m: m.group(1).upper(), str(s))


def attr(s) -> str:
    return str(s).replace('"', "'").replace("\r", " ").replace("\n", " ")


class Tracker:
    """Render state (docs/REPORT_SPEC.md 5.3). Methods return "" or a value, so a template can call them."""

    def __init__(self, entities):
        self.entities = entities
        self.section, self.seen = "", set()
        self.section_ids = OrderedDict()
        self.order, self.terms = [], []
        self.figures, self.appendix = OrderedDict(), []
        self.equations = OrderedDict()

    def start_section(self, sid):
        self.section, self.seen = sid, set()
        self.section_ids.setdefault(sid, [])
        return ""

    def first_mention(self, eid):
        if eid in self.seen:
            return False
        self.seen.add(eid)
        self.section_ids.setdefault(self.section, []).append(eid)
        if eid not in self.order:
            self.order.append(eid)
        return True

    def first_term(self, key):
        if key in self.terms:
            return False
        self.terms.append(key)
        return True

    def figure_number(self, kind):
        return self.figures.setdefault(kind, len(self.figures) + 1)

    def equation_number(self, eid):
        """(1), (2) ... for display equations, in the order they are first placed or referred to."""
        return self.equations.setdefault(eid, len(self.equations) + 1)

    def set_appendix(self, ids):
        self.appendix = list(ids)
        return ""

    def table_letter(self, tid):
        if tid not in self.appendix:
            raise KeyError(f"appendix table '{tid}' is not in set_appendix([...])")
        return chr(65 + self.appendix.index(tid))

    def label_counts(self):
        """How many of the labels named so far come from each source (the About table reads this at its end)."""
        out = {"override": 0, "model": 0, "rule": 0}
        for eid in self.order:
            e = self.entities.get(eid)
            if e:
                out[e["source"]] += 1
        return out

    def used_terms(self):
        return list(self.terms)

    def mentioned_labels(self):
        out = []
        for eid in self.order:
            e = self.entities.get(eid)
            if e:
                name = e["name"] + (f" (in {e['owner_name']})" if e["ambiguous"] and e["owner_name"] else "")
                out.append({"plain": e["plain"], "name": name, "kind_plain": e["kind_plain"], "source": e["source"]})
        return out


def make_env(template_dir=None) -> SandboxedEnvironment:
    env = SandboxedEnvironment(loader=FileSystemLoader(template_dir or TEMPLATE_DIR), undefined=StrictUndefined,
                               autoescape=False, trim_blocks=True, lstrip_blocks=True)
    env.globals.update(num=num, count=count, words=words, of=of, join_and=join_and)
    env.filters.update(cap=cap, sentence=sentence, quote=quote, cell=cell, attr=attr, titlecase=titlecase)
    return env


def _locate(e):
    if isinstance(e, TemplateSyntaxError):
        return e.name or e.filename or "", e.lineno
    tb, file, line = e.__traceback__, "", None
    while tb:
        fn = tb.tb_frame.f_code.co_filename
        if fn.endswith(".j2"):
            file, line = fn, tb.tb_lineno
        tb = tb.tb_next
    return file, line


def _render_once(facts, role, template_dir, all_terms):
    tracker = Tracker(facts["entities"])
    try:
        text = make_env(template_dir).get_template(TEMPLATE_FILES[role]).render(**facts, tracker=tracker,
                                                                                 all_terms=all_terms)
    except Exception as e:                                           # noqa: BLE001 - reported with file and line
        file, line = _locate(e)
        msg = getattr(e, "message", None) or str(e)
        raise TemplateError(msg, os.path.basename(file or TEMPLATE_FILES.get(role, "")), line) from e
    return text, tracker


def render(facts, role, template_dir=None):
    """(intermediate text, tracker). Raises TemplateError. Two passes, no model call: the first collects every SysML
    term the whole report uses, so the executive summary can list them all (`all_terms`) before the later sections
    print them."""
    _, first = _render_once(facts, role, template_dir, [])
    return _render_once(facts, role, template_dir, first.used_terms())


# ---- the intermediate format -----------------------------------------------------------------------------------

FRONT_SUBTITLE = "Summary of the SysML v2 model"


def default_front(facts) -> dict:
    """The title block texts a template would give with its stock wording. Used when a template has no `m.front` call."""
    soi, model = facts.get("soi"), facts.get("model") or {}
    name = soi["plain"] if soi else model.get("plain", "") or "model"
    return {"title": titlecase(name) + (" System Model" if soi else ""), "subtitle": FRONT_SUBTITLE,
            "prepared_for": "Prepared for the " + titlecase(facts.get("audience", ""))}


def parse_front(text, facts) -> dict:
    """The title block from the `<!--@front ...-->` marker of the rendered text; stock wording for anything missing."""
    front = default_front(facts)
    for line in text.replace(chr(13) + chr(10), chr(10)).split(chr(10)):
        m = _MARKER.match(line.strip())
        if m and m.group(1) == "front":
            for k, v in _ATTR.findall(m.group(2)):
                if v.strip():
                    front[k] = " ".join(v.split())
            break
    return front


def _cells(line):
    inner = line.strip()[1:-1] if line.strip().endswith("|") else line.strip()[1:]
    return [c.replace("\\|", "|").strip() for c in re.split(r"(?<!\\)\|", inner)]


def _table(lines):
    rows = [_cells(l) for l in lines]
    rows = [r for r in rows if not all(re.fullmatch(r":?-{3,}:?", c) for c in r)]
    return {"columns": rows[0], "rows": rows[1:]} if rows else None


def parse_report(text, tracker) -> list:
    """Sections with blocks (docs/REPORT_SPEC.md 5.4). Raises TemplateError for text before the first section."""
    lines = [l.rstrip() for l in text.replace("\r\n", "\n").split("\n")]
    sections, st = [], {"sec": None, "pending": None, "para": [], "items": [], "tables": None, "tgroup": []}

    def add(block):
        st["sec"]["blocks"].append(block)

    def take():
        p = st["pending"]
        st["pending"] = None
        return p or {"prov": "template", "field": ""}

    def flush():
        if st["para"]:
            t = re.sub(r" {2,}", " ", " ".join(st["para"])).strip()
            st["para"] = []
            if st["pending"] and st["pending"].get("list_only"):
                st["pending"] = None
            if t:
                p = take()
                add({"type": "text", "prov": p["prov"], **({"field": p["field"]} if p["field"] else {}), "text": t})
                if p["field"] == "questions":
                    st["pending"] = {"prov": "model", "field": "questions", "list_only": True}
        if st["items"]:
            p = take()
            items = [re.sub(r" {2,}", " ", i).strip() for i in st["items"]]
            if p.get("where") is not None:                         # the symbols of the display equation above
                for i in items:
                    sym, _, meaning = i.partition(" :: ")
                    star = meaning.endswith("*")
                    p["where"]["where"].append({"symbol": sym.strip(), "meaning": meaning.rstrip("*").strip(),
                                                "researcher": star})
            elif p.get("keypoints"):
                add({"type": "keypoints", "prov": "template", "items": items})
            else:
                add({"type": "list", "prov": p["prov"], **({"field": p["field"]} if p["field"] else {}),
                     "items": items})
            st["items"] = []
        if st["tables"] is not None:
            if st["tgroup"]:
                t = _table(st["tgroup"])
                if t:
                    st["tables"].append(t)
                st["tgroup"] = []
            if st["tables"]:
                add({**st["tmeta"], "tables": st["tables"]})
            st["tables"] = None

    for line in lines:
        m = _MARKER.match(line.strip())
        if m:
            flush()
            kind, attrs = m.group(1), dict(_ATTR.findall(m.group(2)))
            if kind == "section":
                st["sec"] = {"id": attrs.get("id", ""), "title": attrs.get("title", ""), "blocks": []}
                sections.append(st["sec"])
                st["pending"] = None
            elif kind == "front":
                pass                                               # the title block; read by parse_front
            elif st["sec"] is None:
                raise TemplateError(f"the marker '{kind}' comes before the first section marker")
            elif kind == "static":
                st["pending"] = {"prov": "static", "field": ""}
            elif kind == "synthesis":
                st["pending"] = {"prov": "synthesis", "field": ""}
            elif kind == "note":
                st["pending"] = {"prov": "model", "field": attrs.get("field", "")}
            elif kind == "figure":
                add({"type": "figure", "prov": "parser", "kind": attrs.get("kind", ""), "n": int(attrs.get("n", 0)),
                     "caption": attrs.get("caption", ""), "alt": attrs.get("alt", "")})
            elif kind == "equation":
                eq = {"type": "equation", "prov": "parser", "n": int(attrs.get("n", 0) or 0),
                      "latex": attrs.get("latex", ""), "unicode": attrs.get("unicode", ""),
                      "source": attrs.get("source", ""), "where": []}
                add(eq)
                st["pending"] = {"prov": "parser", "field": "", "where": eq}
            elif kind == "keypoints":
                st["pending"] = {"prov": "template", "field": "", "keypoints": True}
            elif kind == "table":
                st["tables"], st["tgroup"] = [], []
                st["tmeta"] = {"type": "table", "prov": "parser", "id": attrs.get("id", ""),
                               "letter": attrs.get("letter", ""), "title": attrs.get("title", "")}
            else:
                raise TemplateError(f"unknown marker '{kind}'")
            continue
        if st["tables"] is not None:
            if line.strip().startswith("|"):
                st["tgroup"].append(line)
            elif st["tgroup"]:
                t = _table(st["tgroup"])
                if t:
                    st["tables"].append(t)
                st["tgroup"] = []
            if not line.strip() or line.strip().startswith("|"):
                continue
            flush()
        if not line.strip():
            flush()
            continue
        if st["sec"] is None:
            raise TemplateError(f"text before the first section marker: {line.strip()[:60]!r}")
        if line.lstrip().startswith("- ") and not line.startswith(" "):
            if st["para"]:
                flush()
            st["items"].append(line.lstrip()[2:])
        elif st["items"] and line.startswith(" "):
            st["items"][-1] += " " + line.strip()
        else:
            if st["items"]:
                flush()
            st["para"].append(line.strip())
    flush()
    number = 0
    for s in sections:
        s["appendix"] = s["id"] == "appendix"
        if not s["appendix"]:
            number += 1
        s["number"] = None if s["appendix"] else number
        s["ids"] = list(tracker.section_ids.get(s["id"], []))
    return sections
