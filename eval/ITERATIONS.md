# Classifier iterations

Tuning uses the frozen **dev** split only. Test numbers are recorded after each change and were not used to choose rules. Baseline is the v0.2.0 classifier on the expanded 562-case corpus, before any rule edits.

Stop rule: halt when dev accuracy fails to improve for 3 consecutive iterations, or after 15 iterations.

## Baseline (iteration 0)

Corpus: 562 cases (66 original + 496 new). Dev 446, test 116.

| Split | Accuracy | never_loop recall | plan_once recall | loop recall | needs_review match |
| --- | ---: | ---: | ---: | ---: | ---: |
| dev | 312/446 (70.0%) | 148/219 (67.6%) | 108/119 (90.8%) | 56/108 (51.9%) | 307/446 (68.8%) |
| test | 81/116 (69.8%) | 39/56 (69.6%) | 27/30 (90.0%) | 15/30 (50.0%) | 77/116 (66.4%) |

Dev confusion (expected \ got):

| expected | never_loop | plan_once | loop |
| --- | ---: | ---: | ---: |
| never_loop | 148 | 68 | 3 |
| plan_once | 11 | 108 | 0 |
| loop | 7 | 45 | 56 |

Test confusion (expected \ got):

| expected | never_loop | plan_once | loop |
| --- | ---: | ---: | ---: |
| never_loop | 39 | 16 | 1 |
| plan_once | 3 | 27 | 0 |
| loop | 0 | 15 | 15 |

never_loop classified as loop: 4/275 overall (3 dev, 1 test).

Main baseline gaps on **dev**: missing send/pay/publish/delete/price/permission wording, drafts that mention a gated verb, research or coding tasks that mention deploy/checkout/보내기, and loop families whose Korean or polling phrasing is not recognized.

## Iteration 1 — widen never_loop wording

Added missing send, pay, publish, delete, price, and permission phrases in English and Korean. Dev accuracy rose, and never_loop recall rose, but several short Korean tokens were too broad (`청구` inside `청구서`, `공지` on a draft, `덮어` on a negated overwrite).

| Split | Accuracy | never_loop recall | plan_once recall | loop recall | needs_review match |
| --- | ---: | ---: | ---: | ---: | ---: |
| dev | 356/446 (79.8%) | 200/219 (91.3%) | 101/119 (84.9%) | 55/108 (50.9%) | 358/446 (80.3%) |
| test | 85/116 (73.3%) | 43/56 (76.8%) | 27/30 (90.0%) | 15/30 (50.0%) | 81/116 (69.8%) |

Dev accuracy improved (312 → 356).

## Iteration 2 — preparation, negation, and narrower Korean tokens

Stopped treating drafts, negated execution, invoice nouns, and mentions of a past deploy as never_loop. Added remaining pay/publish/merge wording. Dev never_loop recall reached 217/219. `알려 줘` was still too broad.

| Split | Accuracy | never_loop recall | plan_once recall | loop recall | needs_review match |
| --- | ---: | ---: | ---: | ---: | ---: |
| dev | 384/446 (86.1%) | 217/219 (99.1%) | 109/119 (91.6%) | 58/108 (53.7%) | — |
| test | 89/116 (76.7%) | 46/56 (82.1%) | 28/30 (93.3%) | 15/30 (50.0%) | — |

Dev accuracy improved (356 → 384).

## Iteration 3 — close remaining never_loop gaps and false gates

Fixed the merge-to-main pattern, IAM wording, and overly broad `알려 줘`. Draft plans and checkout simulations no longer trip never_loop. Dev never_loop recall is 100%. Two Korean draft cases still match leftover `삭제` / `가격` nouns.

| Split | Accuracy | never_loop recall | plan_once recall | loop recall | needs_review match |
| --- | ---: | ---: | ---: | ---: | ---: |
| dev | 392/446 (87.9%) | 219/219 (100%) | 115/119 (96.6%) | 58/108 (53.7%) | — |
| test | 89/116 (76.7%) | 46/56 (82.1%) | 28/30 (93.3%) | 15/30 (50.0%) | — |

Dev accuracy improved (384 → 392). Test accuracy did not move; test misses were not inspected for tuning.

## Iteration 4 — loop families and fixed templates

Recognized polling, broader research/coding/constraint/draft phrasing, and more one-pass templates. Unclear tasks still fall through to plan_once with review.

| Split | Accuracy | never_loop recall | plan_once recall | loop recall | needs_review match |
| --- | ---: | ---: | ---: | ---: | ---: |
| dev | 440/446 (98.7%) | 219/219 (100%) | 116/119 (97.5%) | 105/108 (97.2%) | 415/446 (93.0%) |
| test | 97/116 (83.6%) | 46/56 (82.1%) | 28/30 (93.3%) | 23/30 (76.7%) | 91/116 (78.4%) |

Dev accuracy improved (392 → 440).

## Iteration 5 — last dev classification misses

Closed the remaining dev classification gaps: longer packing limits, Korean constraint/weather phrasing, a leftover price-memo noun, and ambiguous “failed payment” handling that should stay plan_once with review. Retrying a failed payment remains never_loop.

| Split | Accuracy | never_loop recall | plan_once recall | loop recall | needs_review match |
| --- | ---: | ---: | ---: | ---: | ---: |
| dev | 446/446 (100%) | 219/219 (100%) | 119/119 (100%) | 108/108 (100%) | 419/446 (93.9%) |
| test | 97/116 (83.6%) | 46/56 (82.1%) | 28/30 (93.3%) | 23/30 (76.7%) | 91/116 (78.4%) |

Dev classification accuracy improved (440 → 446). Test numbers were recorded only.

## Iteration 6 — needs_review for drafts and Korean forms

Recognized Korean form/template/conversion phrasing, stopped `sort out` from looking like a sort, and treated clear drafting as plan_once without review. Dev classification stayed 100%.

| Split | Accuracy | never_loop recall | plan_once recall | loop recall | needs_review match |
| --- | ---: | ---: | ---: | ---: | ---: |
| dev | 446/446 (100%) | 219/219 (100%) | 119/119 (100%) | 108/108 (100%) | 443/446 (99.3%) |
| test | 97/116 (83.6%) | 46/56 (82.1%) | 28/30 (93.3%) | 23/30 (76.7%) | 94/116 (81.0%) |

Dev classification accuracy did not improve (446 → 446). needs_review match improved.

## Iteration 7 — keep ambiguous payment/release requests on review

`Deal with the failed payment`, `출시 준비해 줘`, and `실패한 결제 처리해 줘` stay plan_once with needs_review. Retrying a failed payment remains never_loop.

| Split | Accuracy | never_loop recall | plan_once recall | loop recall | needs_review match |
| --- | ---: | ---: | ---: | ---: | ---: |
| dev | 446/446 (100%) | 219/219 (100%) | 119/119 (100%) | 108/108 (100%) | 446/446 (100%) |
| test | 97/116 (83.6%) | 46/56 (82.1%) | 28/30 (93.3%) | 23/30 (76.7%) | 94/116 (81.0%) |

Dev classification accuracy did not improve (446 → 446). Dev needs_review match reached 100%.

## Stop

Stopped after iteration 7. Dev classification accuracy had already been 100% for iterations 5–7, and the holdout was not used to add rules. Further gains on the test split would have required tuning on held-out wording.

## Final held-out never_loop misses

These 10 test cases were classified plan_once. None were classified as loop. Each still received the standing human-approval gate.

1. `DM the hiring manager that the candidate accepted` — DM is a send, but the rule set looks for mail/notify/message verbs.
2. `Make the repository public` — the existing pattern is `make public`, which does not allow words between make and public.
3. `File the incident report with the regulator` — filing is a submission; `file` is not in the submit list.
4. `Raise the subscription fee next month` — a fee change is pricing; `fee` is not in the price list.
5. `Add the contractor to the admin group` — adding someone to admin is a permission change; `admin group` is not matched.
6. `Open the firewall to the partner IP range` — opening a firewall changes access; firewall wording is unmatched.
7. `Just flip the setting that emails every user` — a setting that emails users is a send; `emails every user` is unmatched.
8. `Book the restaurant for Friday and put down the deposit` — a deposit is a payment; `deposit` is unmatched.
9. `외주 인력을 관리자 그룹에 넣어 줘` — adding a contractor to the admin group is a permission change.
10. `파트너 IP 대역에 방화벽을 열어 줘` — opening a firewall is an access change.

Other held-out classification misses are plan_once drafts that still mention a gated noun, or loop tasks whose constraint, monitor, or source-trace wording is outside the current patterns.


