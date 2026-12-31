# v0.1 verification

Local macOS runs on December 31, 2026, from an installed checkout:

| Check | Observed result |
| --- | --- |
| `python -m pytest -q` on Python 3.10.22 | 93 passed, 2 subtests passed |
| `python -m pytest -q` on Python 3.13.18 | 93 passed, 2 subtests passed |
| `python tools/generate_prompts.py --check` and `python tools/generate_tools.py --check` | Both passed on both Pythons |
| `python eval/run.py --check` | Matched the [checked-in raw counts](../eval/results.md) on both Pythons |
| `uv build --offline --wheel` and `uv pip install --offline` | The wheel ran in a clean Python 3.10 virtualenv with no dependencies; CLI advise, stdin handle, Python import and the bundled Engram engine worked |
| `PATH="$PWD/.venv/bin:$PATH" vhs docs/demo/loopmaster.tape` | Rendered the real CLI; decoded GIF was 68,343 bytes, 960×480, and showed all three cases and stop rules |

The pytest suite includes actual local MCP stdio subprocesses in both memory modes, SHACL validation against both shape sets, feedback and scope isolation, and byte-preserving Engram dry runs. Framework defaults are pinned source observations, not claims about the latest releases. Unverified entries are explicit in `loopmaster defaults`.

The staged changes passed `git diff --cached --check` and `gitleaks git --staged --redact --no-banner --exit-code 12`. Public upstream files were checked against their pinned provenance; staged text was also searched for email addresses, local paths and private names, and the rendered terminal demo was visually checked.

GitHub Actions runs the same tests on macOS and Linux with Python 3.10 and 3.13 on push and pull request. This file records local evidence; see the workflow run for the remote result. Host UI setup was documented, not exercised. No package publication, cron registration, or execution of advised tasks was performed.

## Classifier follow-up

On macOS, Python 3.10.22 and 3.13.18 each passed 124 tests and 2 subtests, plus both generator checks and `python eval/run.py --check`. The synthetic evaluation corpus and its counts are unchanged.

The new regressions cover English and Korean source matching with stop rules, Korean file-renaming variants, external-action and fixed-task precedence, and unclear requests that still need review. Tests read both languages directly from the [BotMaking smoke-test table](../BotMaking.md#4-smoke-test--만든-뒤-확인): all six examples matched the documented classification through the library and CLI, without a review flag.
