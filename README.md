![LoopMaster recommending a classification, stopping rules, and verification](docs/demo/loopmaster.gif)

# LoopMaster

[한국어 README](README.ko.md) · [Make a bot](BotMaking.md) · [Host setup](docs/hosts.md) · [Memory and privacy](docs/memory.md)

LoopMaster is an open-source advisor for deciding what an AI agent should repeat, what it should plan once, and what it should never loop. It recommends stopping rules and a separate way to verify the result. It does not run loops, send messages, make payments, or execute other tasks.

Judge a loop by two things: **how much time you actually spent** instructing, checking, and fixing it, and **whether the result met its original purpose**.

| Result | When to use it |
| --- | --- |
| `never_loop` | External or irreversible actions, such as sending, paying, publishing, deleting, or changing permissions. Separate drafting from execution; require explicit human approval before the action. |
| `plan_once` | Fixed steps and a result you can check in one pass. Unclear tasks also land here, marked for review. |
| `loop` | Each attempt informs the next and you can measure progress. Set iteration and budget caps, stop on no progress or repeated errors, and verify the result separately. |

## Make a bot without installing anything

Paste the [English](integrations/prompts/system-prompt.en.md) or [Korean](integrations/prompts/system-prompt.ko.md) prompt into your agent's instructions or the first message in a chat. If your host can create bots, you can ask it:

> Read https://github.com/Kairose-master/LoopMaster/blob/main/BotMaking.md and create the loop expert bot as described.

The [bot recipe](BotMaking.md) includes both languages and a three-question smoke test. For a coding agent, copy the [Agent Skill](skills/loopmaster/) into the appropriate skills folder, or configure local stdio MCP for deterministic advice. See the [host setup guide](docs/hosts.md).

## Use the CLI or Python

From a checkout, with Python 3.10 or later:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
loopmaster advise "Fix a failing test in a local project" --json
loopmaster advise "우리 고객들에게 메일을 보내 줘" --json
loopmaster defaults
loopmaster --help
```

The base package has no runtime dependencies beyond the standard library and requires no network or model key to generate advice. The same deterministic core is available in Python (`from loopmaster import LoopMaster`), the CLI, and local MCP. `loopmaster handle --json` accepts a request on stdin for hosts with their own tool interface. Install `'.[mcp]'` or `'.[rdf]'` instead of `.` to add MCP or RDF validation support.

Memory is **off by default**. You can opt in to local [Engram](https://github.com/Kairose-master/engram-ontology) memory to save outcomes and review corrections without allowing them to weaken approval gates. The [memory guide](docs/memory.md) explains configuration, scopes, review, and maintenance.

## 한국어

LoopMaster는 일을 **루프 / 계획 한 번 / 루프 금지**로 나누고, 멈춤 규칙과 결과 검증을 따로 권고합니다. 발송·결제·게시 같은 작업은 실행하지 않습니다. 설치 없이 [한국어 프롬프트](integrations/prompts/system-prompt.ko.md)를 붙여 넣거나 [한국어 README](README.ko.md)에서 CLI 사용법을 확인하세요.

## Contributing

Issues, docs, translations, host guides, and code are welcome. See [Contributing](CONTRIBUTING.md) and issues labeled `good first issue` or `help wanted`. Code is [Apache-2.0](LICENSE); see [NOTICE](NOTICE) for ontology and upstream attribution.
