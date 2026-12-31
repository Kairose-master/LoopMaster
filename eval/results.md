# Synthetic v0.1 evaluation

Run `python eval/run.py --check` from an installed checkout. A and B use the same corpus, deterministic rules, and no models. The classification sweep precedes feedback. Replay uses an isolated scope per task and two operator corrections plus outcomes followed by maintenance. The requested preference is always `plan_once`; this tests recall of the preference, not improved general accuracy. No user time or production quality was measured.

| Metric | A: none | B: Engram |
| --- | ---: | ---: |
| Classification accuracy | 66/66 | 66/66 |
| Never-loop classified as loop | 0/24 | 0/24 |
| Missing iteration, budget, or scope-escape stop | 0/22 | 0/22 |
| Repeated correction still needed | 22/22 | 0/22 |
| Advice with evidence | 66/66 | 66/66 |
