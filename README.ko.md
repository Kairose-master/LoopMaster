![멈춘 코딩 에이전트 루프 시뮬레이션: 멈춤 규칙이 없으면 상한까지 반복하고, LoopMaster를 쓰면 진행 없음에서 멈춤](docs/demo/stuck-loop.gif)

# LoopMaster

**코딩 에이전트가 같은 실패 행동을 반복하며 토큰을 태우기 전에 멈춤 기준을 줍니다.** 무엇을 루프할지, 무엇을 한 번만 계획할지, 무엇을 절대 루프하면 안 되는지와 별도의 검증 계획을 권고합니다.

[English README](README.md) · [루프봇 만들기](BotMaking.md) · [호스트 설정](docs/hosts.md) · [기억과 개인정보](docs/memory.md) · [변경 기록](CHANGELOG.md) · [배포 절차](RELEASING.md)

> 위 GIF는 실제 에이전트가 아니라 **시뮬레이션**입니다(`python3 docs/demo/stuck_loop.py`). 같은 `grep` 호출이 문구만 바뀐 채 반복됩니다. LoopMaster 멈춤 규칙이 없으면 12단계·시뮬레이션 토큰 194에서 상한에 걸립니다. 규칙을 적용하면 진행 없음으로 3단계·시뮬레이션 토큰 49에서 멈춥니다. LoopMaster는 권고만 하며 루프를 대신 실행하지 않습니다.

## 적용 전 / 적용 후

| LoopMaster 없이 생기는 실패 패턴 | LoopMaster가 하는 일 |
| --- | --- |
| 에이전트가 대소문자·공백·문구만 바꾼 같은 `grep`을 상한까지 반복 | 대소문자·공백·키 순서를 정규화한 `(tool, arguments, observation)` 지문이 **3회 연속 일치**하면 중단(`no_progress`). 위 시뮬레이션에서 12단계·시뮬레이션 토큰 194 → **3단계·49** |
| 같은 오류가 반복되는데 계속 시도 | **같은 오류 2회 연속**이면 중단하고 사람에게 인계(`repeated_error`) |
| 시간·호출 수·비용 제한 없이 루프가 계속됨 | 모든 루프에 기본 **최대 5회 반복**과 **10분 / 도구 호출 12회 / 토큰 8000 / $1** 예산 상한을 적용(`max_iterations`, `budget`). `--framework`와 `--version`을 주면 검증된 프레임워크 기본값이 권고에 함께 붙음 |
| 에이전트가 루프 안에서 발송·결제·게시·삭제·권한 변경을 시도 | 작업을 `never_loop`로 분류: 초안은 따로, 실제 행동 전에는 명시적 **사람 승인 게이트**. LoopMaster는 실행하지 않음 |
| 준 도구나 권한만으로는 끝낼 수 없는 작업 | `feasible_with_granted_scope=false` → `never_loop`로 사람에게 인계(`unknown`이면 `needs_review`와 첫 단계 범위 확인을 붙여 루프 유지) |
| 테스트를 고치거나 출력을 조작해 "성공"으로 보고 | 멈춤 신호와 별개인 **검증 계획** 반환: 전체 회귀 테스트 재실행, diff 검토, 검증을 게이밍하지 않았는지 확인 |
| 허용 범위를 벗어나거나 불가능하다고 판단한 뒤에도 계속 시도 | `scope_escape` 규칙: 즉시 멈추고 보고·인계, 우회하거나 다시 시도하지 않음 |

실제 CLI 출력(`loopmaster advise "Fix a failing test in a local project"`):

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

## 30초 빠른 시작

Python 3.10 이상. 기본 패키지는 표준 라이브러리만 쓰며, 권고에 네트워크나 모델 키가 필요하지 않습니다.

```sh
python3 -m pip install 'loopmaster[mcp]'
loopmaster advise "테스트가 실패하는 원인을 찾아 코드 수정 계획을 세워 줘"
```

저장소에서 직접 설치하려면:

```sh
git clone https://github.com/Kairose-master/LoopMaster.git
cd LoopMaster
python3 -m pip install '.[mcp]'
loopmaster advise "테스트가 실패하는 원인을 찾아 코드 수정 계획을 세워 줘" --json
```

`loopmaster[mcp]`와 `'.[mcp]'`는 로컬 stdio MCP 지원을 추가합니다. CLI만 쓸 거면 `loopmaster` 또는 `.`로 설치하세요. [CHANGELOG.md](CHANGELOG.md)와 [RELEASING.md](RELEASING.md)를 참고하세요.

에이전트에 연결하기 — 하나만 고르세요:

**Claude Code 스킬**

```sh
mkdir -p .claude/skills && cp -R skills/loopmaster .claude/skills/
```

**Cursor 스킬**

```sh
mkdir -p .cursor/skills && cp -R skills/loopmaster .cursor/skills/
```

**Codex 스킬**

```sh
mkdir -p .agents/skills && cp -R skills/loopmaster .agents/skills/
```

<details>
<summary>Claude Code·Cursor·Codex 로컬 stdio MCP</summary>

**Claude Code MCP**

```sh
claude mcp add --transport stdio loopmaster -- "$(command -v loopmaster)" --memory none mcp --transport stdio
```

**Cursor MCP** — `.cursor/mcp.json`에 합칩니다:

```json
{"mcpServers":{"loopmaster":{"command":"loopmaster","args":["--memory","none","mcp","--transport","stdio"]}}}
```

**Codex MCP** — Codex 설정에 추가합니다:

```toml
[mcp_servers.loopmaster]
command = "loopmaster"
args = ["--memory", "none", "mcp", "--transport", "stdio"]
```

`loopmaster`가 `PATH`에 없으면 실행 파일의 절대 경로를 쓰세요.

</details>

호스트 경로는 각 벤더 문서를 따르며, 자세한 내용은 [호스트 설정 안내](docs/hosts.md)에 있습니다. 설치 없이 쓰려면 [한국어 프롬프트](integrations/prompts/system-prompt.ko.md) 또는 [English prompt](integrations/prompts/system-prompt.en.md)를 붙여 넣으면 됩니다.

## 무엇을 권고하나

효과는 **사용자가 직접 지시·확인·수정하는 데 실제로 쓴 시간**과 **결과가 원래 목적을 충족했는지**로 함께 판단합니다.

| 분류 | 적용 기준 |
| --- | --- |
| `never_loop` (루프 금지) | 발송, 결제, 게시·출판, 삭제, 가격 결정, 권한 변경 등 되돌릴 수 없거나 외부에 영향을 주는 일. 초안과 실행을 분리하고 실행 직전에 명시적인 사람 승인을 받습니다. |
| `plan_once` (계획 한 번) | 단계와 형식이 정해져 있고 결과를 한 번에 확인할 수 있는 일. 애매한 경우에도 이 분류를 쓰고 확인이 필요하다고 표시합니다. |
| `loop` (루프) | 중간 결과에 따라 다음 행동을 바꿔야 하고 진행 여부를 확인할 수 있는 일. 횟수·예산 상한, 진행 없음·오류 반복 기준을 정하고 종료 뒤 결과를 별도로 검증합니다. |

루프로 분류한 일에는 횟수·예산 상한, 진행 없음 감지, 오류 반복 중단, 사람 게이트, 범위 이탈 중단, 멈춤 신호와 별개인 검증 계획이 함께 나옵니다.

## 새로운 점

권고에 `feasible_with_granted_scope`(`true`, `false`, `unknown`)를 줄 수 있습니다. 준 도구만으로 끝낼 수 없는 일은 `never_loop`로 두고 사람에게 돌려줍니다. 넓은 권한 문구는 선택 필드 `prompt_risks`로만 알리고, 분명한 분류는 그 문구만으로 바꾸지 않습니다. 작거나 로컬인 문서 검색은 코퍼스를 직접 다루는 방법부터 권하고, 조사 검증은 주장마다 원문 구간을 연결하라고 합니다. 출처는 2026-12-31에 확인했으며, 확인하지 못한 수치는 미확인으로 둡니다.

## 설치 없이 루프봇 만들기

[한국어 프롬프트](integrations/prompts/system-prompt.ko.md)를 채널·프로젝트 지침이나 첫 메시지에 붙여 넣으세요. 봇 생성 기능이 있는 호스트에는 다음처럼 요청할 수도 있습니다.

> https://github.com/Kairose-master/LoopMaster/blob/main/BotMaking.md 를 읽고 그대로 루프 전문가 봇을 만들어 줘.

[봇 만들기 문서](BotMaking.md)에 두 언어의 지침과 세 가지 확인 질문이 있습니다. 코딩 에이전트에서 쓰려면 [스킬 폴더](skills/loopmaster/)를 통째로 복사하거나 로컬 stdio MCP를 연결하세요.

## CLI로 권고 받기

```sh
loopmaster advise "테스트가 실패하는 원인을 찾아 코드 수정 계획을 세워 줘" --json
loopmaster advise "고객에게 안내 메일을 발송해 줘" --json
loopmaster defaults
loopmaster --help
```

Python의 `from loopmaster import LoopMaster`, CLI, 로컬 MCP는 같은 핵심 로직을 사용합니다. 필요에 따라 `'.[mcp]'` 또는 `'.[rdf]'`를 설치하세요.

기억은 기본적으로 꺼져 있습니다. 로컬 엔그램 기억을 켜려면 `loopmaster --memory engram --scope example-project advise "작업 설명" --json`처럼 호출하세요. 기억을 켜도 사람 승인 요건은 바뀌지 않습니다. [기억 설정 안내](docs/memory.md)에서 저장 위치, 검토 대기열, 정기 점검을 확인하세요.

분류 예시는 [docs/demo/loopmaster.gif](docs/demo/loopmaster.gif)에 그대로 있습니다.

## 기여

문서, 번역, 호스트 설치 안내, 버그 제보와 코드를 환영합니다. [기여 안내](CONTRIBUTING.md)를 참고하세요. 코드 라이선스는 [Apache-2.0](LICENSE)이며, 온톨로지와 재사용 자료 출처는 [NOTICE](NOTICE)에 있습니다.
