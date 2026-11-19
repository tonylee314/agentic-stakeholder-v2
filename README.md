# SysML Lens

SysML Lens explains a SysML v2 model to the person who has to use it. You upload a textual `.sysml` file. A parser reads it
without any model. Four pillar agents (requirements, structure, behavior, packages) analyze it in parallel on VT ARC-hosted
LLMs, an independent validator checks their claims against the file, and a synthesizer collects what passed. A React GUI then
shows the model as the nine traditional SysML diagrams and explains it to a mechanical engineer, a project manager or a systems engineer.
This is a PhD research prototype (Virginia Tech, Cognitive Engineering).

## Problem and research questions

SysML models are dense. Engineers who do not model cannot read them, so systems engineers re-explain each model by hand after
every edit. SysML Lens tries to do that explaining, and to show how far each statement can be trusted.

- **RQ1.** Can an agentic system generate faithful, role-specific explanations of SysML models for SE, ME and PM roles?
- **RQ2.** Do role-specific explanations improve comprehension and accuracy on model questions for those roles?

## Quick start

Run every command from the folder that contains `run_sysml.py`.

```
python -m pip install -r requirements_sysml.txt   # includes Jinja2 (3.1 or later), which renders the Final Report templates
cp .env.example .env              # PowerShell: copy .env.example .env. Then add your ARC key (see docs/ARC_SETUP.md)
python run_sysml.py check         # must print "endpoint OK" and list models
python run_sysml.py serve         # open http://127.0.0.1:8080
```

A first analysis takes 1 to 3 minutes; the same file opens instantly next time. The example models are in `examples/`: `Fischertechnik.sysml`, `lawnmowerPackage.sysml` and `milk_frother.sysml`. Test-only models are in `tests_fixtures/`.

**Without a key:** `python run_sysml.py serve --mock` runs everything on an offline fake model. The fake Behavior agent fails the
automatic check once and the fake validator rejects Packages once, so you can watch both kinds of selective redo.
`MOCK_DELAY=2.5 python run_sysml.py serve --mock` slows each uncached mock call so you can watch the progress screen.

**Usual demo setup:** `python serve_hosted.py` serves on the hosted ARC API only (no cluster job). See [docs/ARC_SETUP.md](docs/ARC_SETUP.md).

## Commands

```
python run_sysml.py serve [--mock] [--port 8080]
python serve_hosted.py [port]                                  # hosted API only, default port 8090
python run_sysml.py analyze examples/milk_frother.sysml [--fresh] [--threshold 0.9]
python run_sysml.py parse   examples/milk_frother.sysml        # parser only, no model call
python run_sysml.py check                                      # pillar endpoint and validator endpoint
python run_sysml.py report  examples/milk_frother.sysml --role mechanical|pm|se|all [--mock] [--out DIR] [--notes] [--docx]
                                                               # Final Report per role (needs a saved analysis; --mock may run the mock one;
                                                               # --notes adds model-written notes, --docx also writes a Word file)
python run_sysml.py eval    examples/milk_frother.sysml --condition text|views|both|all [--n 30] [--mock]
python test_sysml_agents.py                                    # offline tests
```

## Settings (`.env`)

`serve` reads `.env` once at startup; restart it after an edit. Never share or commit `.env`.

| key | what |
|---|---|
| `ARC_LLM_API_KEY` | your personal ARC key |
| `ARC_LLM_BASE_URL` | `https://llm-api.arc.vt.edu/api/v1`, as the ARC docs print it |
| `ARC_LLM_MODEL` | pillar model, a name from `python run_sysml.py check` (example `gpt-oss-120b`) |
| `ARC_LLM_SYNTH_MODEL` | optional: a different model for the synthesizer |
| `ARC_LLM_VALIDATOR_MODEL` | the validator's model. Use a different one than `ARC_LLM_MODEL`; `claude-on-arc` is recommended. Empty means the pillar model |
| `ARC_LLM_VALIDATOR_BASE_URL`, `ARC_LLM_VALIDATOR_API_KEY` | the validator's endpoint and key, only if they differ from the pillars' |
| `PASS_THRESHOLD`, `MAX_REDO` | automatic-check score a pillar needs (0 to 1, default 0.8); redos allowed for a failing pillar (default 2) |
| `RUN_MAX_CALLS`, `RUN_TIMEOUT_S` | run budget, default 24 calls and 900 s |
| `CLAIM_CHECK` | 1 (default) fact-checks every Guide answer and, when notes are on, the Final Report notes on the validator model; 0 turns it off |
| `SYSML_REPORT_NOTES` | 0 (default): the Final Report holds no model-written text. 1 adds short notes and their fact check (2 calls per role), see [docs/REPORT_SPEC.md](docs/REPORT_SPEC.md) section 7 |
| `LLM_BACKEND`, `LLM_TEMPERATURE`, `LLM_MAX_TOKENS` | `openai` (ARC or any compatible server) or `mock`; default 0.2; default 8000, see [docs/ARC_SETUP.md](docs/ARC_SETUP.md) |
| `LLM_JSON_MODE` | set to 0 if a model rejects `response_format`; the client also falls back on its own |
| `HOST`, `PORT` | where `serve` listens, default 127.0.0.1 and 8080 |

`LLM_CHAT_KWARGS` (a vLLM `chat_template_kwargs` JSON string, normally empty) is read by `sysml_agents/config.py` but is not in `.env.example`.

## Where to read next

| file | content |
|---|---|
| [CLAUDE.md](CLAUDE.md) | rules and a module map for any AI session in this repo |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | pipeline, the two validation gates, the research behind each design choice, the GUI, personas, limits |
| [docs/DIAGRAMS.md](docs/DIAGRAMS.md) | the nine SysML diagrams: catalog and ids, spec shape, notation per type, what each example shows, known gaps |
| [docs/ARC_SETUP.md](docs/ARC_SETUP.md) | hosted ARC API, self-hosted vLLM under `ai4mbse`, cluster job reminders |
| [docs/STATUS.md](docs/STATUS.md) | current state, open to-dos, planned next, evaluation numbers, changelog |
| [docs/TASK_WALKTHROUGHS.md](docs/TASK_WALKTHROUGHS.md) | three role-based task scripts, observation sheet, interface audit |
| [docs/STUDY_PROTOCOL.md](docs/STUDY_PROTOCOL.md) | the pilot study for RQ2 |
| [docs/CATIA_BUILD_GUIDE.md](docs/CATIA_BUILD_GUIDE.md) | how to rebuild the milk frother by hand in CATIA Magic (Cameo) 2024x as a reference model and possible external baseline (not part of the pilot) |
| [docs/REPORT_SPEC.md](docs/REPORT_SPEC.md) | the per-role Final Report format (version 3: no model-written text by default, title block, Word export; backend built, UI in progress), with the facts, the template language and a rendered milk frother sample |
| [docs/ARTIFACT_EVIDENCE.md](docs/ARTIFACT_EVIDENCE.md) | the documents each role relies on, with sources: the evidence behind the report sections |
| [docs/PRESENTATION_MATERIALS.md](docs/PRESENTATION_MATERIALS.md) | slide notes (a dated snapshot) |
| [sysml_agents/web_src/README.md](sysml_agents/web_src/README.md) | UI development commands, tokens, the diagram renderer and how to add a shape or type |
| [README_ARC.md](README_ARC.md) | the template's study runs on ARC (the design-fixation study); not part of SysML Lens |
