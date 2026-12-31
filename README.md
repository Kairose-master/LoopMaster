![Stuck coding-agent loop simulation: without stop rules the loop hits a hard cap; with LoopMaster it stops on no progress](docs/demo/stuck-loop.gif)

# LoopMaster

**Stop coding agents from repeating the same action and burning tokens.** LoopMaster tells you what to loop, what to plan once, and what never to loop, then gives stop rules and a separate verification plan.

[한국어 README](README.ko.md) · [Make a bot](BotMaking.md) · [Host setup](docs/hosts.md) · [Memory and privacy](docs/memory.md) · [Release steps](RELEASING.md)

The GIF above is a **simulation**, not a live agent. The same `grep` call repeats with wording-only changes. Without LoopMaster stop rules it hits a hard cap of 12 steps and 194 simulated tokens. With LoopMaster it stops after 3 steps and 49 simulated tokens on no-progress. Reproduce it with `python3 docs/demo/stuck_loop.py`. LoopMaster advises; it does not run the loop.

## 30-second install

Python 3.10 or later. From a checkout:

```sh
git clone https://github.com/Kairose-master/LoopMaster.git
cd LoopMaster
python3 -m pip install '.[mcp]'
```

After the first PyPI release, the same extras install as `python3 -m pip install 'loopmaster[mcp]'`. Until then, install from this repository. See [RELEASING.md](RELEASING.md). The base package uses only the standard library. Advice needs no network and no model key.

One-command setup, from the checkout, after install:

**Claude Code skill**

```sh
mkdir -p .claude/skills && cp -R skills/loopmaster .claude/skills/
```

**Claude Code MCP**

```sh
claude mcp add --transport stdio loopmaster -- "$(command -v loopmaster)" --memory none mcp --transport stdio
```

**Cursor skill**

```sh
mkdir -p .cursor/skills && cp -R skills/loopmaster .cursor/skills/
```

**Cursor MCP** — merge into `.cursor/mcp.json`:

```json
{"mcpServers":{"loopmaster":{"command":"loopmaster","args":["--memory","none","mcp","--transport","stdio"]}}}
```

**Codex skill**

```sh
mkdir -p .agents/skills && cp -R skills/loopmaster .agents/skills/
```

**Codex MCP** — add to Codex config:

```toml
[mcp_servers.loopmaster]
command = "loopmaster"
args = ["--memory", "none", "mcp", "--transport", "stdio"]
```

If `loopmaster` is not on `PATH`, use the absolute executable path. Host paths follow vendor docs; see the [host setup guide](docs/hosts.md). Prompt-only use needs no install: paste the [English prompt](integrations/prompts/system-prompt.en.md) or [Korean prompt](integrations/prompts/system-prompt.ko.md).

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
