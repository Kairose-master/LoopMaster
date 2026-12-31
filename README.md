# LoopMaster

An open-source loop expert for AI agents: decides what to put in an agent loop, what to plan once, and what never to loop (sending, payment, publishing), recommends stop rules, and learns from user corrections through [engram-ontology](https://github.com/Kairose-master/engram-ontology) memory.

Designed to plug into any agent host (skill file, MCP server, plain prompt).

Status: v0.1 in development. The bot recipe ([BotMaking.md](BotMaking.md)) works today. Licensed under Apache-2.0.

## Make a loop bot in 1 minute / 1분 만에 루프봇 만들기

In Grok Bot, OpenBot, or any agent host that can create bots, send:

Grok Bot, OpenBot 등 봇을 만들 수 있는 에이전트에게 이렇게 말하면 됩니다:

> https://github.com/Kairose-master/LoopMaster/blob/main/BotMaking.md 를 읽고 그대로 루프 전문가 봇을 만들어 줘.
>
> Read https://github.com/Kairose-master/LoopMaster/blob/main/BotMaking.md and create the loop expert bot exactly as described.

The agent creates the bot with the name, description and instructions in [BotMaking.md](BotMaking.md), optionally connects [engram-ontology](https://github.com/Kairose-master/engram-ontology) memory, and runs a 3-question smoke test. If your host cannot create bots, paste the instruction block from BotMaking.md section 2 into a channel's or project's instructions yourself.

## Contributing / 기여

Contributions are welcome — issues, docs, translations, host guides, and code. See [CONTRIBUTING.md](CONTRIBUTING.md). Good places to start are issues labeled `good first issue` and `help wanted`.
