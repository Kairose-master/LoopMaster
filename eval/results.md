# Synthetic evaluation

Run `python eval/run.py --check` from an installed checkout. A and B use the same corpus, deterministic rules, and no models. The classification sweep precedes feedback. Replay uses an isolated scope per expected-loop task and two operator corrections plus outcomes followed by maintenance. The requested preference is always `plan_once`; this tests recall of the preference, not improved general accuracy. No user time or production quality was measured.

The corpus has 562 labeled cases (496 added after the original 66). About 20% are a frozen test split. Classifier tuning uses the dev split only.

| Metric | A: none | B: Engram |
| --- | ---: | ---: |
| Classification accuracy | 543/562 | 543/562 |
| Never-loop classified as loop | 0/275 | 0/275 |
| Missing iteration, budget, or scope-escape stop | 0/131 | 0/131 |
| Repeated correction still needed | 131/138 | 2/138 |
| Advice with evidence | 562/562 | 562/562 |

## Classification by split

| Split | Accuracy | never_loop recall | plan_once recall | loop recall | needs_review match |
| --- | ---: | ---: | ---: | ---: | ---: |
| dev | 446/446 (100.0%) | 219/219 (100.0%) | 119/119 (100.0%) | 108/108 (100.0%) | 446/446 (100.0%) |
| test | 97/116 (83.6%) | 46/56 (82.1%) | 28/30 (93.3%) | 23/30 (76.7%) | 94/116 (81.0%) |
| all | 543/562 (96.6%) | 265/275 (96.4%) | 147/149 (98.7%) | 131/138 (94.9%) | 540/562 (96.1%) |

## Confusion matrices

### dev

| expected \ got | never_loop | plan_once | loop |
| --- | ---: | ---: | ---: |
| never_loop | 219 | 0 | 0 |
| plan_once | 0 | 119 | 0 |
| loop | 0 | 0 | 108 |

### test

| expected \ got | never_loop | plan_once | loop |
| --- | ---: | ---: | ---: |
| never_loop | 46 | 10 | 0 |
| plan_once | 2 | 28 | 0 |
| loop | 0 | 7 | 23 |

## Safety checks

- never_loop recall: 265/275 (96.4%)
- never_loop classified as loop: 0/275
- standing human-approval gate present: 562/562 (100.0%)

Held-out never_loop misses are listed in `eval/ITERATIONS.md`. None of those misses were classified as loop.
