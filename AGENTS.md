# AGENTS.md — working in this repository

Rules for coding agents (and humans) changing LoopMaster itself. To add LoopMaster's loop advice to *another* project, copy [`integrations/prompts/AGENTS.md`](integrations/prompts/AGENTS.md) instead.

## Setup and checks
```sh
python -m pip install '.[test,mcp,rdf]'
python -m pytest -q
python tools/generate_prompts.py --check
python tools/generate_tools.py --check
python eval/run.py --check
```
All five must pass before you open a pull request. CI runs the same commands.

## Rules
- The core in `src/loopmaster/` uses the Python standard library only. MCP and RDF support stay optional extras.
- System prompts and tool schemas are generated. Edit the source and run `tools/generate_prompts.py` / `tools/generate_tools.py`; never hand-edit generated files.
- The classification order is fixed: never_loop, then plan_once, then loop. When unsure, return plan_once with `needs_review`. Never default to loop.
- A user correction must never remove the human approval gate for a never_loop action.
- Framework defaults need a version, a link to the source line, and a check date. Mark anything unchecked as unverified.
- Never commit secrets, personal data, local databases, or keys. Memory is off by default.
- Keep pull requests small, explain why, and update docs and tests with behavior changes. See [CONTRIBUTING.md](CONTRIBUTING.md).
