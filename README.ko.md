# LoopMaster

[English README](README.md) · [루프봇 만들기](BotMaking.md) · [호스트 설정](docs/hosts.md) · [기억과 개인정보](docs/memory.md)

LoopMaster는 AI 에이전트에게 무엇을 반복할지, 무엇을 한 번만 계획할지, 무엇을 반복해서는 안 될지 권고하는 오픈소스 도구입니다. 멈춤 규칙과 결과 검증 방법은 구분해서 제안합니다. 루프를 대신 돌리거나 발송·결제·게시 등 실제 작업을 실행하지 않습니다.

효과는 **사용자가 직접 지시·확인·수정하는 데 실제로 쓴 시간**과 **결과가 원래 목적을 충족했는지**로 함께 판단합니다.

| 분류 | 적용 기준 |
| --- | --- |
| `never_loop` (루프 금지) | 발송, 결제, 게시·출판, 삭제, 가격 결정, 권한 변경 등 되돌릴 수 없거나 외부에 영향을 주는 일. 초안과 실행을 분리하고 실행 직전에 명시적인 사람 승인을 받습니다. |
| `plan_once` (계획 한 번) | 단계와 형식이 정해져 있고 결과를 한 번에 확인할 수 있는 일. 애매한 경우에도 이 분류를 쓰고 확인이 필요하다고 표시합니다. |
| `loop` (루프) | 중간 결과에 따라 다음 행동을 바꿔야 하고 진행 여부를 확인할 수 있는 일. 횟수·예산 상한, 진행 없음·오류 반복 기준을 정하고 종료 뒤 결과를 별도로 검증합니다. |

## 설치 없이 루프봇 만들기

[한국어 프롬프트](integrations/prompts/system-prompt.ko.md)를 채널·프로젝트 지침이나 첫 메시지에 붙여 넣으세요. 봇 생성 기능이 있는 호스트에는 다음처럼 요청할 수도 있습니다.

> https://github.com/Kairose-master/LoopMaster/blob/main/BotMaking.md 를 읽고 그대로 루프 전문가 봇을 만들어 줘.

[봇 만들기 문서](BotMaking.md)에 두 언어의 지침과 세 가지 확인 질문이 있습니다. 코딩 에이전트에서 쓰려면 [스킬 폴더](skills/loopmaster/)를 통째로 복사하거나 로컬 stdio MCP를 연결하세요. 설치 위치와 예시는 [호스트 설정 안내](docs/hosts.md)에 있습니다.

## CLI로 권고 받기

저장소를 내려받은 뒤 Python 3.10 이상에서 실행합니다.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
loopmaster advise "테스트가 실패하는 원인을 찾아 코드 수정 계획을 세워 줘" --json
loopmaster advise "고객에게 안내 메일을 발송해 줘" --json
loopmaster defaults
loopmaster --help
```

기본 설치는 Python 표준 라이브러리만 사용하며, 권고를 생성할 때 네트워크나 모델 API 키가 필요하지 않습니다. Python의 `from loopmaster import LoopMaster`, CLI, 로컬 MCP는 같은 핵심 로직을 사용합니다. 필요에 따라 `'.[mcp]'` 또는 `'.[rdf]'`를 설치하세요.

기억은 기본적으로 꺼져 있습니다. 로컬 엔그램 기억을 켜려면 `loopmaster --memory engram --scope example-project advise "작업 설명" --json`처럼 호출하세요. 기억을 켜도 사람 승인 요건은 바뀌지 않습니다. [기억 설정 안내](docs/memory.md)에서 저장 위치, 검토 대기열, 정기 점검을 확인하세요.

## 기여

문서, 번역, 호스트 설치 안내, 버그 제보와 코드를 환영합니다. [기여 안내](CONTRIBUTING.md)를 참고하세요. 코드 라이선스는 [Apache-2.0](LICENSE)이며, 온톨로지와 재사용 자료 출처는 [NOTICE](NOTICE)에 있습니다.
