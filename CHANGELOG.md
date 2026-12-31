# Changelog

## 0.2.0 — 2026-12-31

Advice from [PR #5](https://github.com/Kairose-master/LoopMaster/pull/5):

- Gate loops on `feasible_with_granted_scope`. A task that cannot be finished with the granted tools is `never_loop` and is handed back to a human. Unknown feasibility keeps a justified loop, sets `needs_review`, and adds a first-step scope check.
- Add a `scope_escape` stop rule and a verification step that the result was not achieved by gaming the check.
- Report broad-permission wording in optional `prompt_risks` without changing a clear classification.
- Prefer direct corpus interaction for small or local search corpora, and require claim-to-span links plus an independent spot-check for research loops.
- Keep Engram schema changes as proposals until a human approves them.
