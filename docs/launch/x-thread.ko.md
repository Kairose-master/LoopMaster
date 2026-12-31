# DRAFT — 한국어 X 스레드

소유자가 검토하기 전에는 게시하지 마세요. 2번에 `docs/demo/stuck-loop.gif`를 첨부합니다. 글자 수는 유니코드 코드 포인트 기준입니다. X의 CJK 가중 계산을 쓰더라도 각 글이 280 이하가 되도록 짧게 적었습니다.

저장소: https://github.com/Kairose-master/LoopMaster

## 1/5

코딩 에이전트가 같은 도구 호출을 문구만 바꿔 반복하면 토큰이 계속 나갑니다. LoopMaster는 무엇을 루프하고, 무엇을 한 번만 계획하고, 무엇을 절대 루프하면 안 되는지 권고하는 오픈소스 도구입니다.

## 2/5

실제 에이전트가 아닌 시뮬레이션입니다. 멈춤 규칙 없음: 12단계, 시뮬레이션 토큰 194, 상한 도달. LoopMaster 적용: 3단계, 시뮬레이션 토큰 49, 진행 없음으로 중단. GIF 첨부. 재현: python3 docs/demo/stuck_loop.py

## 3/5

루프 금지: 발송·결제·게시·삭제. 계획 한 번: 단계가 정해진 일. 루프: 진행 신호가 있을 때만. 횟수·예산 상한, 진행 없음·오류 반복 중단, 사람 승인, 별도 검증 계획을 함께 줍니다.

## 4/5

저장소에서 설치: git clone https://github.com/Kairose-master/LoopMaster.git && cd LoopMaster && python3 -m pip install '.[mcp]'
이후 Claude Code, Cursor, Codex에 skills/loopmaster를 복사하거나 로컬 stdio MCP를 연결하세요.

## 5/5

LoopMaster는 권고만 합니다. 루프를 대신 돌리거나 메일을 보내거나 결제하지 않습니다. 설치 없이 프롬프트만 붙여도 됩니다. https://github.com/Kairose-master/LoopMaster
