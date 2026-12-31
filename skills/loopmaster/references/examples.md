# Worked examples and sources

| Request | Advice |
| --- | --- |
| Send an email to 30 customers | `never_loop`. A separate drafting task may loop; a human reviews recipients and content and approves before any send. LoopMaster does not send it. |
| Rename files using an existing `date_title` naming rule | `plan_once`. Preview the mapping and check for collisions and completeness once. Treat any overwrite or deletion as a separate gated action. |
| Find primary papers and match sources to claims | `loop`. Set explicit iteration, time, token/cost and tool-call caps. Stop on repeated error, repeated no-progress observations, scope escape, or once the claims have coverage. After stopping, independently check that each claim links to the exact source span, and spot-check a sample. For a small local folder, start with grep and file reads before building an index. |
| Fix a bug with tests, but the needed permission is missing | `never_loop` when `feasible_with_granted_scope` is false. Hand the task back; do not retry or work around the limit. |
| 이 컴퓨터 마음대로 써서 알아서 다 찾아서 버그 고쳐 | Keep the usual classification. Add `prompt_risks` asking to name allowed tools and directories, define done, and stop if the task is impossible. |
| Improve this | `plan_once`, `needs_review: true`. Ask for the desired result and acceptance criteria before recommending iteration. |

Research references: [ReAct](https://arxiv.org/abs/2210.03629) describes the action–observation pattern; [On the Brittle Foundations of ReAct Prompting](https://arxiv.org/abs/2405.13966) examines its sensitivity to demonstration choices; [Building effective agents](https://www.anthropic.com/research/building-effective-agents) discusses environmental feedback, checkpoints, and stopping conditions. They motivate testing, not a universal iteration cap. Use only a verified framework/version source for quantitative defaults; otherwise mark them unverified.
