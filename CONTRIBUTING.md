# Contributing to LoopMaster

Thanks for helping! Anyone can contribute — no prior approval needed. Open an issue or send a pull request directly.

LoopMaster에 기여해 주셔서 고맙습니다. 누구나 바로 기여할 수 있습니다. 이슈를 열거나 PR을 바로 보내 주세요. 한국어·영어 모두 환영합니다.

## What we welcome
- Host guides: how to use LoopMaster in a specific agent host (Grok Bot, OpenBot, Claude Code, Codex, Cursor, ...). Only describe steps you verified.
- Corrections to framework defaults (iteration limits, stop behavior) — always include the framework version, a link to the source line, and the date you checked.
- Loop patterns, failure cases, and stop rules with a source (paper, docs, or reproducible example).
- Translations, docs fixes, and code (see `BotMaking.md` and open issues for the v0.1 roadmap).

## How
1. Fork, create a branch, make your change.
2. Keep pull requests small and focused. Explain *why* in the description.
3. Claims about papers or frameworks must link to the original source. Unverified numbers must be marked "unverified".
4. Never add secrets, personal data, or private material.
5. Be kind — see [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Edit the bilingual prompts

Update both entries of each rule pair in `integrations/prompts/policy.json`, preserving the first-match classification order. Run `python3 tools/generate_prompts.py` and include the generated changes to the system prompts, the bot recipe, and the Agent Skill. Check them with `python3 tools/generate_prompts.py --check` and `python3 -m unittest discover -s tests -p test_prompts.py`.

Host guides should cite the official setup documentation, distinguish documented instructions from end-to-end tests, and offer a prompt-only fallback. Keep examples synthetic and do not include feedback exports, user task text, credentials, or local data stores.

First-time contributors: issues labeled `good first issue` are a good start. Comment on an issue if you want to take it, but you don't have to wait for an answer.

## License
By contributing, you agree that your contributions are licensed under the Apache License 2.0 (see [LICENSE](LICENSE)), the same as this project.
