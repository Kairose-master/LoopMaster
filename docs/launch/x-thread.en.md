# DRAFT — English X thread

Do not post until the owner reviews this copy. Attach `docs/demo/stuck-loop.gif` to post 2. Character counts are Unicode code points.

Repo: https://github.com/Kairose-master/LoopMaster

## 1/5

Coding agents can repeat the same tool call with tiny wording changes and keep spending tokens. LoopMaster is an open-source advisor: what to loop, what to plan once, and what never to loop.

## 2/5

Simulation, not a live agent. Without stop rules: 12 steps, 194 simulated tokens, hard cap. With LoopMaster: 3 steps, 49 simulated tokens, stopped on no-progress. GIF in this post. Reproduce: python3 docs/demo/stuck_loop.py

## 3/5

never_loop: send, pay, publish, delete. plan_once: fixed steps. loop: only with a progress signal, iteration and budget caps, no-progress and repeated-error stops, a human gate, and a separate verification plan.

## 4/5

Install from the repo: git clone https://github.com/Kairose-master/LoopMaster.git && cd LoopMaster && python3 -m pip install '.[mcp]'
Then copy skills/loopmaster into Claude Code, Cursor, or Codex, or add the local stdio MCP server.

## 5/5

LoopMaster advises. It does not run the loop, send mail, or take payment. Prompt-only use needs no install. Code: https://github.com/Kairose-master/LoopMaster
