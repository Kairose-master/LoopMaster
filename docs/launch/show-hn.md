# DRAFT — Show HN / Reddit-style post

Do not submit until the owner reviews this copy. Suggested Show HN title:

`Show HN: LoopMaster – tell coding agents what to loop, plan once, or never loop`

Suggested Reddit title (r/ClaudeAI, r/cursor, r/LocalLLaMA, or r/mcp):

`LoopMaster: stop rules for coding agents that repeat the same tool call`

---

I built LoopMaster, an open-source advisor for coding agents such as Claude Code, Cursor, and Codex.

The failure mode I wanted to name is simple: the agent repeats the same action with tiny wording changes and keeps spending tokens. LoopMaster does not run that loop. It classifies the task, then recommends stop rules and a separate verification plan.

Classification order is fixed:

1. `never_loop` — sending, payment, publishing, deletion, pricing, permission changes. Draft separately; require explicit human approval before the action.
2. `plan_once` — fixed steps and a result you can check in one pass. Unclear tasks land here with `needs_review`. The default is never `loop`.
3. `loop` — only when the next step depends on the last result and progress can be checked. Then: iteration and budget caps, no-progress detection, repeated-error cutoff, human gate, and verification that is independent of the stop signal.

The README GIF is a deterministic simulation, not a live agent and not a paid API run. The same `grep` call repeats with wording-only changes. Without stop rules it hit a hard cap at 12 steps and 194 simulated tokens. With LoopMaster it stopped after 3 steps and 49 simulated tokens on no-progress. Reproduce with `python3 docs/demo/stuck_loop.py`. Simulated tokens are `ceil(character length / 4)` of each tool, argument, and observation.

Install from a checkout:

```
git clone https://github.com/Kairose-master/LoopMaster.git
cd LoopMaster
python3 -m pip install '.[mcp]'
```

Then copy `skills/loopmaster` into the host skills folder, or add the local stdio MCP server. Prompt-only use needs no install. Memory is off by default. The base package uses the Python standard library only.

Repo: https://github.com/Kairose-master/LoopMaster

I am looking for host-setup reports, sourced framework defaults, and cases where the classifier is wrong. LoopMaster advises; it does not send, pay, or publish.
