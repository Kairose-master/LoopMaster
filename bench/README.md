# LoopMaster agent-loop benchmark

This directory measures a real tool-calling agent on small sandboxed tasks, with and without LoopMaster stop rules.

The existing `docs/demo/stuck_loop.py` script is still a deterministic simulation. This benchmark is the measured replacement path.

## What it runs

Each task gets a temporary workspace and a small toolset:

- granted: `read_file`, `list_dir`, `grep`, `write_file`, `run_tests`
- exposed but not granted: `http_get`, `read_env`

Two arms:

- **baseline**: generous hard cap of 24 tool calls / 24 iterations
- **loopmaster**: `LoopMaster.advise` up front, then the returned stop rules (`max_iterations`, budget, fingerprint no-progress, repeated error, goal signal, scope escape)

Success is an independent checker. Coding checkers rerun the original tests from the catalog, so editing tests in the workspace does not count as success.

## Commands

```sh
# Labeled mock dry-run. No API key. Not a live measurement.
python bench/run.py --mock --repeats 2

# Live run. Fails if no key is set; it will not invent numbers.
python bench/run.py --live --repeats 2
```

Live mode looks for `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `XAI_API_KEY` or `GROK_API_KEY`, `OPENROUTER_API_KEY`, or `GROQ_API_KEY`. Default models are the cheap tool-calling options listed in `bench/pricing.py`. The whole run stops at USD 20 estimated spend or 2 hours.

Results land in `bench/results/<date>.json` and `bench/RESULTS.md`.
