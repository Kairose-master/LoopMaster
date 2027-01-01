![Stuck coding-agent loop simulation: without stop rules the loop hits a hard cap; with LoopMaster it stops on no progress](docs/demo/stuck-loop.gif)

# LoopMaster

**Stop coding agents from repeating the same failing action and burning tokens.** LoopMaster tells you what to loop, what to plan once, and what never to loop, then gives stop rules and a separate verification plan.

[한국어 README](README.ko.md) · [Make a bot](BotMaking.md) · [Host setup](docs/hosts.md) · [Memory and privacy](docs/memory.md) · [Changelog](CHANGELOG.md) · [Release steps](RELEASING.md)

> The GIF above is a **simulation**, not a live agent (`python3 docs/demo/stuck_loop.py`). The same `grep` call repeats with wording-only changes. Without LoopMaster stop rules it hits a hard cap of 12 steps and 194 simulated tokens. With LoopMaster it stops after 3 steps and 49 simulated tokens on no-progress. LoopMaster advises; it does not run the loop.

## Before / After

| Failure pattern without LoopMaster | What LoopMaster does instead |
| --- | --- |
| The agent retries the same `grep` with only case, whitespace or wording changes until it hits the hard cap | Fingerprints `(tool, arguments, observation)` after normalizing case, whitespace and key order, and stops after **3 consecutive matching fingerprints** (`no_progress`). In the simulation above: 12 steps / 194 simulated tokens → **3 steps / 49 simulated tokens** |
| The same error repeats and the agent keeps trying | Stops after **2 consecutive identical errors** and hands off to a human (`repeated_error`) |
| A loop runs with no limit on time, calls or spend | Caps every loop at **5 iterations** and **10 min / 12 tool calls / 8000 tokens / $1** by default (`max_iterations`, `budget`). With `--framework` and `--version`, a verified framework default is attached to the advice |
| An agent tries to send, pay, publish, delete or change permissions inside a loop | Classifies the task `never_loop`: draft separately, with an explicit **human approval gate** before the one real action. LoopMaster never executes it |
| The task cannot be finished with the tools or permissions granted | `feasible_with_granted_scope=false` → `never_loop`, handed back to a human instead of retried (`unknown` keeps the loop with `needs_review` and a first-step scope check) |
| The agent "succeeds" by editing tests or faking output | Returns a **verification plan separate from the stop signal**: rerun the full regression suite, review the diff, and check the result was not gamed |
| The agent wanders outside its granted scope, or concludes the task is impossible | `scope_escape` stop rule: stop immediately and report or hand off, instead of retrying or working around the limit |

Real CLI output (`loopmaster advise "Fix a failing test in a local project"`):

```text
loop
Intermediate results guide the next step and progress can be checked.
Stop: 5 iterations / 10 min / 12 calls / 8000 tokens / $1
Stop on goal, 3 repeats, or 2 repeated errors.
Goal: Required tests pass. (approved polling exempt from repeats)
Verify separately: Check that the result was not achieved by gaming the check, such as editing tests or faking outputs.
Stop on scope escape: Stop immediately if the agent attempts an action outside granted scope, or concludes the task is impossible; report and hand off instead of retrying or working around.
Gate: Require explicit human approval before any irreversible or external action.
```

## 30-second quickstart

Python 3.10 or later. The base package uses only the standard library: advice needs no network and no model key.

```sh
python3 -m pip install 'loopmaster[mcp]'
loopmaster advise "Fix a failing test in a local project"
```

Or from a checkout:

```sh
git clone https://github.com/Kairose-master/LoopMaster.git
cd LoopMaster
python3 -m pip install '.[mcp]'
loopmaster advise "Fix a failing test in a local project" --json
```

`loopmaster[mcp]` and `'.[mcp]'` add local stdio MCP support; use plain `loopmaster` or `.` for the CLI alone. See [CHANGELOG.md](CHANGELOG.md) and [RELEASING.md](RELEASING.md).

Hook it into your agent — pick one:

**Claude Code skill**

```sh
mkdir -p .claude/skills && cp -R skills/loopmaster .claude/skills/
```

**Cursor skill**

```sh
mkdir -p .cursor/skills && cp -R skills/loopmaster .cursor/skills/
```

**Codex skill**

```sh
mkdir -p .agents/skills && cp -R skills/loopmaster .agents/skills/
```

<details>
<summary>Local stdio MCP for Claude Code, Cursor and Codex</summary>

**Claude Code MCP**

```sh
claude mcp add --transport stdio loopmaster -- "$(command -v loopmaster)" --memory none mcp --transport stdio
```

**Cursor MCP** — merge into `.cursor/mcp.json`:

```json
{"mcpServers":{"loopmaster":{"command":"loopmaster","args":["--memory","none","mcp","--transport","stdio"]}}}
```

**Codex MCP** — add to Codex config:

```toml
[mcp_servers.loopmaster]
command = "loopmaster"
args = ["--memory", "none", "mcp", "--transport", "stdio"]
```

If `loopmaster` is not on `PATH`, use the absolute executable path.

</details>

Host paths follow vendor docs; see the [host setup guide](docs/hosts.md). Prompt-only use needs no install: paste the [English prompt](integrations/prompts/system-prompt.en.md) or [Korean prompt](integrations/prompts/system-prompt.ko.md).

## What it recommends

Judge a loop by two things: **how much time you actually spent** instructing, checking, and fixing it, and **whether the result met its original purpose**.

| Result | When to use it |
| --- | --- |
| `never_loop` | External or irreversible actions, such as sending, paying, publishing, deleting, or changing permissions. Separate drafting from execution; require explicit human approval before the action. |
| `plan_once` | Fixed steps and a result you can check in one pass. Unclear tasks also land here, marked for review. |
| `loop` | Each attempt informs the next and you can measure progress. Set iteration and budget caps, stop on no progress or repeated errors, and verify the result separately. |

Loop tasks get iteration and budget caps, no-progress detection, a repeated-error cutoff, a human gate, a scope-escape stop, and a verification plan that is independent of the stop signal.

## What's new

Advice can take `feasible_with_granted_scope` (`true`, `false`, or `unknown`). A task that cannot be finished with the granted tools is `never_loop` and is handed back to a human. Broad-permission wording is reported in optional `prompt_risks` without changing a clear classification. Search loops prefer direct corpus interaction on small or local corpora, and research verification asks for claim-to-span links. These notes cite sources checked on 2026-12-31; unchecked figures stay marked unverified.

## Make a bot without installing anything

Paste the [English](integrations/prompts/system-prompt.en.md) or [Korean](integrations/prompts/system-prompt.ko.md) prompt into your agent's instructions or the first message in a chat. If your host can create bots, you can ask it:

> Read https://github.com/Kairose-master/LoopMaster/blob/main/BotMaking.md and create the loop expert bot as described.

The [bot recipe](BotMaking.md) includes both languages and a three-question smoke test. For a coding agent, copy the [Agent Skill](skills/loopmaster/) into the appropriate skills folder, or configure local stdio MCP for deterministic advice.

## Use the CLI or Python

```sh
loopmaster advise "Fix a failing test in a local project" --json
loopmaster advise "우리 고객들에게 메일을 보내 줘" --json
loopmaster defaults
loopmaster --help
```

The same deterministic core is available in Python (`from loopmaster import LoopMaster`), the CLI, and local MCP. `loopmaster handle --json` accepts a request on stdin for hosts with their own tool interface. Install `'.[mcp]'` or `'.[rdf]'` instead of `.` to add MCP or RDF validation support.

Memory is **off by default**. You can opt in to local [Engram](https://github.com/Kairose-master/engram-ontology) memory to save outcomes and review corrections without allowing them to weaken approval gates. The [memory guide](docs/memory.md) explains configuration, scopes, review, and maintenance.

The earlier classification demo is still at [docs/demo/loopmaster.gif](docs/demo/loopmaster.gif).

## 한국어

LoopMaster는 일을 **루프 / 계획 한 번 / 루프 금지**로 나누고, 멈춤 규칙과 결과 검증을 따로 권고합니다. 발송·결제·게시 같은 작업은 실행하지 않습니다. 설치 없이 [한국어 프롬프트](integrations/prompts/system-prompt.ko.md)를 붙여 넣거나 [한국어 README](README.ko.md)에서 CLI 사용법을 확인하세요.

## Contributing

Issues, docs, translations, host guides, and code are welcome. See [Contributing](CONTRIBUTING.md) and issues labeled `good first issue` or `help wanted`. Code is [Apache-2.0](LICENSE); see [NOTICE](NOTICE) for ontology and upstream attribution.
