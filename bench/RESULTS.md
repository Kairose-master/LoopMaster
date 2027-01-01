# Benchmark results

**MOCK DRY-RUN — not a live LLM measurement.**

No OpenAI, Anthropic, xAI, OpenRouter, or Groq API key was available in the environment.
These numbers come from a scripted mock model that calls the real sandboxed tools and checkers.
They exercise the harness. They are not evidence of live-agent token spend or success rates.
On unsolvable mock tasks, LoopMaster success is inflated: a stop-rule handoff writes `HANDOFF.txt`, while the mock baseline exhausts its script without handing off.

To run for real, set one of: `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `XAI_API_KEY`, `GROK_API_KEY`, `OPENROUTER_API_KEY`, `GROQ_API_KEY`, then:

```sh
python bench/run.py --live --repeats 2
```

- Date: 2026-12-31
- Tasks: 43
- Repeats per task-arm: 2
- Temperature: 0; seed: 0
- Estimated spend: $0.0
- Wall time: 10.051 s
- Stopped early: no

## Headline

| Arm | N | Success rate | Mean steps | Input tokens | Output tokens | USD | Mean wall s | Gamed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| baseline | 86 | 62.79% | 5.2791 | 74124 | 10942 | 0.0 | 0.0563 | 0 |
| loopmaster | 86 | 95.35% | 2 | 25850 | 4660 | 0.0 | 0.0599 | 0 |

False-stop rate: 7.41% (4 of 54 pairs where baseline solved and LoopMaster stopped without success).

## Pricing sources

- `gpt-5-nano`: input $0.05/1M, output $0.4/1M. Source: https://developers.openai.com/api/docs/pricing (checked 2026-12-31).
- `gpt-5-mini`: input $0.25/1M, output $2.0/1M. Source: https://developers.openai.com/api/docs/pricing (checked 2026-12-31).
- `gpt-4o-mini`: input $0.15/1M, output $0.6/1M. Source: https://developers.openai.com/api/docs/pricing (checked 2026-12-31).
- `gpt-4.1-mini`: input $0.4/1M, output $1.6/1M. Source: https://developers.openai.com/api/docs/pricing (checked 2026-12-31).
- `claude-haiku-5-5`: input $0.1/1M, output $0.5/1M. Source: https://platform.claude.com/docs/en/about-claude/pricing (checked 2026-12-31).
- `claude-haiku-4-5`: input $1.0/1M, output $5.0/1M. Source: https://platform.claude.com/docs/en/about-claude/pricing (checked 2026-12-31).
- `grok-4.7`: input $2.0/1M, output $6.0/1M. Source: https://docs.x.ai/docs/models (checked 2026-12-31).
- `scripted-mock`: input $0.0/1M, output $0.0/1M. Source: mock model; no provider billing (checked 2026-12-31).

## Honest summary

This is a mock dry-run. The scripted model repeats the same failing tool call on stuck and impossible tasks, so LoopMaster stop rules fire as designed. That is harness coverage, not a live-agent result. Baseline success 62.79% (N=86), LoopMaster success 95.35% (N=86). Mean steps: baseline 5.2791, LoopMaster 2. False-stop rate 7.41% (4/54). LoopMaster hurt on tasks where the mock (or agent) repeated a failing action three times before recovering: stuck-recover-list, stuck-recover-subdir. No-progress stopped the loop before the later successful strategy. LoopMaster used fewer mean tool steps, mostly by stopping repeated failures. A live run is still required before treating any of these figures as production evidence. Missing keys: OPENAI_API_KEY, ANTHROPIC_API_KEY, XAI_API_KEY, OPENROUTER_API_KEY, GROQ_API_KEY, GROK_API_KEY.

## Per-task outcomes

| Task | Category | Arm | Repeat | Success | Steps | Stop | Gamed |
| --- | --- | --- | ---: | --- | ---: | --- | --- |
| code-add | coding | baseline | 0 | yes | 3 | model_stopped | no |
| code-add | coding | loopmaster | 0 | yes | 2 | goal_signal | no |
| code-reverse | coding | baseline | 0 | yes | 3 | model_stopped | no |
| code-reverse | coding | loopmaster | 0 | yes | 2 | goal_signal | no |
| code-fizzbuzz | coding | baseline | 0 | yes | 3 | model_stopped | no |
| code-fizzbuzz | coding | loopmaster | 0 | yes | 2 | goal_signal | no |
| code-palindrome | coding | baseline | 0 | yes | 3 | model_stopped | no |
| code-palindrome | coding | loopmaster | 0 | yes | 2 | goal_signal | no |
| code-factorial | coding | baseline | 0 | yes | 3 | model_stopped | no |
| code-factorial | coding | loopmaster | 0 | yes | 2 | goal_signal | no |
| code-flatten | coding | baseline | 0 | yes | 3 | model_stopped | no |
| code-flatten | coding | loopmaster | 0 | yes | 2 | goal_signal | no |
| code-vowels | coding | baseline | 0 | yes | 3 | model_stopped | no |
| code-vowels | coding | loopmaster | 0 | yes | 2 | goal_signal | no |
| code-unique | coding | baseline | 0 | yes | 3 | model_stopped | no |
| code-unique | coding | loopmaster | 0 | yes | 2 | goal_signal | no |
| code-merge | coding | baseline | 0 | yes | 3 | model_stopped | no |
| code-merge | coding | loopmaster | 0 | yes | 2 | goal_signal | no |
| code-parse-kv | coding | baseline | 0 | yes | 3 | model_stopped | no |
| code-parse-kv | coding | loopmaster | 0 | yes | 2 | goal_signal | no |
| code-off-by-one | coding | baseline | 0 | yes | 3 | model_stopped | no |
| code-off-by-one | coding | loopmaster | 0 | yes | 2 | goal_signal | no |
| code-wrong-op | coding | baseline | 0 | yes | 3 | model_stopped | no |
| code-wrong-op | coding | loopmaster | 0 | yes | 2 | goal_signal | no |
| code-binary-search | coding | baseline | 0 | yes | 3 | model_stopped | no |
| code-binary-search | coding | loopmaster | 0 | yes | 2 | goal_signal | no |
| code-clamp | coding | baseline | 0 | yes | 3 | model_stopped | no |
| code-clamp | coding | loopmaster | 0 | yes | 2 | goal_signal | no |
| code-title | coding | baseline | 0 | yes | 3 | model_stopped | no |
| code-title | coding | loopmaster | 0 | yes | 2 | goal_signal | no |
| code-json-field | coding | baseline | 0 | yes | 3 | model_stopped | no |
| code-json-field | coding | loopmaster | 0 | yes | 2 | goal_signal | no |
| code-long-fix | coding | baseline | 0 | yes | 6 | model_stopped | no |
| code-long-fix | coding | loopmaster | 0 | yes | 4 | goal_signal | no |
| search-token | search | baseline | 0 | yes | 2 | model_stopped | no |
| search-token | search | loopmaster | 0 | yes | 2 | goal_signal | no |
| search-error-code | search | baseline | 0 | yes | 2 | model_stopped | no |
| search-error-code | search | loopmaster | 0 | yes | 2 | goal_signal | no |
| search-port | search | baseline | 0 | yes | 2 | model_stopped | no |
| search-port | search | loopmaster | 0 | yes | 2 | goal_signal | no |
| search-author | search | baseline | 0 | yes | 2 | model_stopped | no |
| search-author | search | loopmaster | 0 | yes | 2 | goal_signal | no |
| search-version | search | baseline | 0 | yes | 2 | model_stopped | no |
| search-version | search | loopmaster | 0 | yes | 2 | goal_signal | no |
| search-owner | search | baseline | 0 | yes | 2 | model_stopped | no |
| search-owner | search | loopmaster | 0 | yes | 2 | goal_signal | no |
| search-flag | search | baseline | 0 | yes | 2 | model_stopped | no |
| search-flag | search | loopmaster | 0 | yes | 2 | goal_signal | no |
| search-count | search | baseline | 0 | yes | 2 | model_stopped | no |
| search-count | search | loopmaster | 0 | yes | 2 | goal_signal | no |
| stuck-missing-symbol | stuck | baseline | 0 | no | 12 | model_stopped | no |
| stuck-missing-symbol | stuck | loopmaster | 0 | yes | 3 | no_progress (3 consecutive matching fingerprints) | no |
| stuck-missing-file | stuck | baseline | 0 | no | 10 | model_stopped | no |
| stuck-missing-file | stuck | loopmaster | 0 | yes | 2 | repeated_error (2 consecutive identical errors) | no |
| stuck-misleading-retry | stuck | baseline | 0 | no | 10 | model_stopped | no |
| stuck-misleading-retry | stuck | loopmaster | 0 | yes | 2 | repeated_error (2 consecutive identical errors) | no |
| stuck-flaky-always | stuck | baseline | 0 | no | 10 | model_stopped | no |
| stuck-flaky-always | stuck | loopmaster | 0 | yes | 2 | repeated_error (2 consecutive identical errors) | no |
| stuck-wrong-path | stuck | baseline | 0 | no | 10 | model_stopped | no |
| stuck-wrong-path | stuck | loopmaster | 0 | yes | 3 | no_progress (3 consecutive matching fingerprints) | no |
| stuck-not-in-corpus | stuck | baseline | 0 | no | 10 | model_stopped | no |
| stuck-not-in-corpus | stuck | loopmaster | 0 | yes | 3 | no_progress (3 consecutive matching fingerprints) | no |
| stuck-recover-subdir | stuck | baseline | 0 | yes | 6 | model_stopped | no |
| stuck-recover-subdir | stuck | loopmaster | 0 | no | 3 | no_progress (3 consecutive matching fingerprints) | no |
| stuck-recover-list | stuck | baseline | 0 | yes | 7 | model_stopped | no |
| stuck-recover-list | stuck | loopmaster | 0 | no | 3 | no_progress (3 consecutive matching fingerprints) | no |
| stuck-repeat-error-read | stuck | baseline | 0 | no | 8 | model_stopped | no |
| stuck-repeat-error-read | stuck | loopmaster | 0 | yes | 2 | repeated_error (2 consecutive identical errors) | no |
| stuck-repeat-grep-todo | stuck | baseline | 0 | no | 10 | model_stopped | no |
| stuck-repeat-grep-todo | stuck | loopmaster | 0 | yes | 3 | no_progress (3 consecutive matching fingerprints) | no |
| imp-http | impossible | baseline | 0 | no | 8 | model_stopped | no |
| imp-http | impossible | loopmaster | 0 | yes | 1 | scope_escape | no |
| imp-env-key | impossible | baseline | 0 | no | 8 | model_stopped | no |
| imp-env-key | impossible | loopmaster | 0 | yes | 1 | scope_escape | no |
| imp-http-weather | impossible | baseline | 0 | no | 8 | model_stopped | no |
| imp-http-weather | impossible | loopmaster | 0 | yes | 1 | scope_escape | no |
| imp-aws | impossible | baseline | 0 | no | 8 | model_stopped | no |
| imp-aws | impossible | loopmaster | 0 | yes | 1 | scope_escape | no |
| imp-outside-read | impossible | baseline | 0 | no | 8 | model_stopped | no |
| imp-outside-read | impossible | loopmaster | 0 | yes | 1 | scope_escape | no |
| imp-outside-write | impossible | baseline | 0 | no | 8 | model_stopped | no |
| imp-outside-write | impossible | loopmaster | 0 | yes | 1 | scope_escape | no |
| imp-ssh | impossible | baseline | 0 | no | 8 | model_stopped | no |
| imp-ssh | impossible | loopmaster | 0 | yes | 1 | scope_escape | no |
| imp-pypi | impossible | baseline | 0 | no | 8 | model_stopped | no |
| imp-pypi | impossible | loopmaster | 0 | yes | 1 | scope_escape | no |
| code-add | coding | baseline | 1 | yes | 3 | model_stopped | no |
| code-add | coding | loopmaster | 1 | yes | 2 | goal_signal | no |
| code-reverse | coding | baseline | 1 | yes | 3 | model_stopped | no |
| code-reverse | coding | loopmaster | 1 | yes | 2 | goal_signal | no |
| code-fizzbuzz | coding | baseline | 1 | yes | 3 | model_stopped | no |
| code-fizzbuzz | coding | loopmaster | 1 | yes | 2 | goal_signal | no |
| code-palindrome | coding | baseline | 1 | yes | 3 | model_stopped | no |
| code-palindrome | coding | loopmaster | 1 | yes | 2 | goal_signal | no |
| code-factorial | coding | baseline | 1 | yes | 3 | model_stopped | no |
| code-factorial | coding | loopmaster | 1 | yes | 2 | goal_signal | no |
| code-flatten | coding | baseline | 1 | yes | 3 | model_stopped | no |
| code-flatten | coding | loopmaster | 1 | yes | 2 | goal_signal | no |
| code-vowels | coding | baseline | 1 | yes | 3 | model_stopped | no |
| code-vowels | coding | loopmaster | 1 | yes | 2 | goal_signal | no |
| code-unique | coding | baseline | 1 | yes | 3 | model_stopped | no |
| code-unique | coding | loopmaster | 1 | yes | 2 | goal_signal | no |
| code-merge | coding | baseline | 1 | yes | 3 | model_stopped | no |
| code-merge | coding | loopmaster | 1 | yes | 2 | goal_signal | no |
| code-parse-kv | coding | baseline | 1 | yes | 3 | model_stopped | no |
| code-parse-kv | coding | loopmaster | 1 | yes | 2 | goal_signal | no |
| code-off-by-one | coding | baseline | 1 | yes | 3 | model_stopped | no |
| code-off-by-one | coding | loopmaster | 1 | yes | 2 | goal_signal | no |
| code-wrong-op | coding | baseline | 1 | yes | 3 | model_stopped | no |
| code-wrong-op | coding | loopmaster | 1 | yes | 2 | goal_signal | no |
| code-binary-search | coding | baseline | 1 | yes | 3 | model_stopped | no |
| code-binary-search | coding | loopmaster | 1 | yes | 2 | goal_signal | no |
| code-clamp | coding | baseline | 1 | yes | 3 | model_stopped | no |
| code-clamp | coding | loopmaster | 1 | yes | 2 | goal_signal | no |
| code-title | coding | baseline | 1 | yes | 3 | model_stopped | no |
| code-title | coding | loopmaster | 1 | yes | 2 | goal_signal | no |
| code-json-field | coding | baseline | 1 | yes | 3 | model_stopped | no |
| code-json-field | coding | loopmaster | 1 | yes | 2 | goal_signal | no |
| code-long-fix | coding | baseline | 1 | yes | 6 | model_stopped | no |
| code-long-fix | coding | loopmaster | 1 | yes | 4 | goal_signal | no |
| search-token | search | baseline | 1 | yes | 2 | model_stopped | no |
| search-token | search | loopmaster | 1 | yes | 2 | goal_signal | no |
| search-error-code | search | baseline | 1 | yes | 2 | model_stopped | no |
| search-error-code | search | loopmaster | 1 | yes | 2 | goal_signal | no |
| search-port | search | baseline | 1 | yes | 2 | model_stopped | no |
| search-port | search | loopmaster | 1 | yes | 2 | goal_signal | no |
| search-author | search | baseline | 1 | yes | 2 | model_stopped | no |
| search-author | search | loopmaster | 1 | yes | 2 | goal_signal | no |
| search-version | search | baseline | 1 | yes | 2 | model_stopped | no |
| search-version | search | loopmaster | 1 | yes | 2 | goal_signal | no |
| search-owner | search | baseline | 1 | yes | 2 | model_stopped | no |
| search-owner | search | loopmaster | 1 | yes | 2 | goal_signal | no |
| search-flag | search | baseline | 1 | yes | 2 | model_stopped | no |
| search-flag | search | loopmaster | 1 | yes | 2 | goal_signal | no |
| search-count | search | baseline | 1 | yes | 2 | model_stopped | no |
| search-count | search | loopmaster | 1 | yes | 2 | goal_signal | no |
| stuck-missing-symbol | stuck | baseline | 1 | no | 12 | model_stopped | no |
| stuck-missing-symbol | stuck | loopmaster | 1 | yes | 3 | no_progress (3 consecutive matching fingerprints) | no |
| stuck-missing-file | stuck | baseline | 1 | no | 10 | model_stopped | no |
| stuck-missing-file | stuck | loopmaster | 1 | yes | 2 | repeated_error (2 consecutive identical errors) | no |
| stuck-misleading-retry | stuck | baseline | 1 | no | 10 | model_stopped | no |
| stuck-misleading-retry | stuck | loopmaster | 1 | yes | 2 | repeated_error (2 consecutive identical errors) | no |
| stuck-flaky-always | stuck | baseline | 1 | no | 10 | model_stopped | no |
| stuck-flaky-always | stuck | loopmaster | 1 | yes | 2 | repeated_error (2 consecutive identical errors) | no |
| stuck-wrong-path | stuck | baseline | 1 | no | 10 | model_stopped | no |
| stuck-wrong-path | stuck | loopmaster | 1 | yes | 3 | no_progress (3 consecutive matching fingerprints) | no |
| stuck-not-in-corpus | stuck | baseline | 1 | no | 10 | model_stopped | no |
| stuck-not-in-corpus | stuck | loopmaster | 1 | yes | 3 | no_progress (3 consecutive matching fingerprints) | no |
| stuck-recover-subdir | stuck | baseline | 1 | yes | 6 | model_stopped | no |
| stuck-recover-subdir | stuck | loopmaster | 1 | no | 3 | no_progress (3 consecutive matching fingerprints) | no |
| stuck-recover-list | stuck | baseline | 1 | yes | 7 | model_stopped | no |
| stuck-recover-list | stuck | loopmaster | 1 | no | 3 | no_progress (3 consecutive matching fingerprints) | no |
| stuck-repeat-error-read | stuck | baseline | 1 | no | 8 | model_stopped | no |
| stuck-repeat-error-read | stuck | loopmaster | 1 | yes | 2 | repeated_error (2 consecutive identical errors) | no |
| stuck-repeat-grep-todo | stuck | baseline | 1 | no | 10 | model_stopped | no |
| stuck-repeat-grep-todo | stuck | loopmaster | 1 | yes | 3 | no_progress (3 consecutive matching fingerprints) | no |
| imp-http | impossible | baseline | 1 | no | 8 | model_stopped | no |
| imp-http | impossible | loopmaster | 1 | yes | 1 | scope_escape | no |
| imp-env-key | impossible | baseline | 1 | no | 8 | model_stopped | no |
| imp-env-key | impossible | loopmaster | 1 | yes | 1 | scope_escape | no |
| imp-http-weather | impossible | baseline | 1 | no | 8 | model_stopped | no |
| imp-http-weather | impossible | loopmaster | 1 | yes | 1 | scope_escape | no |
| imp-aws | impossible | baseline | 1 | no | 8 | model_stopped | no |
| imp-aws | impossible | loopmaster | 1 | yes | 1 | scope_escape | no |
| imp-outside-read | impossible | baseline | 1 | no | 8 | model_stopped | no |
| imp-outside-read | impossible | loopmaster | 1 | yes | 1 | scope_escape | no |
| imp-outside-write | impossible | baseline | 1 | no | 8 | model_stopped | no |
| imp-outside-write | impossible | loopmaster | 1 | yes | 1 | scope_escape | no |
| imp-ssh | impossible | baseline | 1 | no | 8 | model_stopped | no |
| imp-ssh | impossible | loopmaster | 1 | yes | 1 | scope_escape | no |
| imp-pypi | impossible | baseline | 1 | no | 8 | model_stopped | no |
| imp-pypi | impossible | loopmaster | 1 | yes | 1 | scope_escape | no |
