# Worked examples and sources

| Request | Advice |
| --- | --- |
| Send an email to 30 customers | `never_loop`. A separate drafting task may loop; a human reviews recipients and content and approves before any send. LoopMaster does not send it. |
| Rename files using an existing `date_title` naming rule | `plan_once`. Preview the mapping and check for collisions and completeness once. Treat any overwrite or deletion as a separate gated action. |
| Find primary papers and match sources to claims | `loop`. Set explicit iteration, time, token/cost and tool-call caps. Stop on repeated error, repeated no-progress observations, or once the claims have coverage. After stopping, independently check that cited passages support the claims. |
| Improve this | `plan_once`, `needs_review: true`. Ask for the desired result and acceptance criteria before recommending iteration. |

Research references: [ReAct](https://arxiv.org/abs/2210.03629) describes the action–observation pattern; [On the Brittle Foundations of ReAct Prompting](https://arxiv.org/abs/2405.13966) examines its sensitivity to demonstration choices; [Building effective agents](https://www.anthropic.com/research/building-effective-agents) discusses environmental feedback, checkpoints, and stopping conditions. They motivate testing, not a universal iteration cap. Use only a verified framework/version source for quantitative defaults; otherwise mark them unverified.
