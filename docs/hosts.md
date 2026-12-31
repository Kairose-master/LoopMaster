# Use LoopMaster in an agent host

LoopMaster advises; it does not run tasks or authorize irreversible actions. Choose one integration to start. The [English prompt](../integrations/prompts/system-prompt.en.md) and [Korean prompt](../integrations/prompts/system-prompt.ko.md) work without installing LoopMaster, including as the first message in a chat. They use the same policy as the Agent Skill, but prompt-only answers depend on the host model and need not match the deterministic CLI.

| Host | Preferred setup | Plain-prompt fallback |
| --- | --- | --- |
| Claude Code | Copy the entire `skills/loopmaster/` folder into `.claude/skills/` in the project or `~/.claude/skills/` for your account. Ask for LoopMaster advice or invoke `/loopmaster`. See [Claude Code skills](https://code.claude.com/docs/en/skills). | Paste either language's prompt into the chat. |
| Codex | Copy `skills/loopmaster/` into `.agents/skills/` in the repo or `$HOME/.agents/skills/` for your account. Ask Codex to use the `loopmaster` skill. See [Codex skills](https://developers.openai.com/codex/skills). | Paste either prompt into the chat or merge it into your project's existing `AGENTS.md` with a heading saying it applies only to loop advice. See [Codex AGENTS.md guidance](https://developers.openai.com/codex/guides/agents-md). |
| Cursor | Copy `skills/loopmaster/` into the project's `.cursor/skills/` folder. For deterministic advice, use the local MCP setup below. See [Cursor skills](https://cursor.com/docs/context/skills) and [Cursor MCP](https://cursor.com/docs/context/mcp). | Paste either prompt into the chat. |
| OpenBot (`openbot-hub/openbot`) | In a dedicated channel, put either complete prompt in the channel's instructions. OpenBot's [channel documentation](https://github.com/openbot-hub/openbot/blob/main/docs/architecture/channels-and-messaging.md) describes the instructions field and isolated memory. The local stdio MCP setup for this host is unverified. | Paste either prompt into the chat. |
| Grok Bot | Create a dedicated Bot and paste the full prompt as its first message. See [Create and manage Bots](https://docs.grok.com/grok-bot/bots). Local stdio MCP has been run successfully as a connector in a Grok Bot account, registered with `--memory engram --scope <scope> mcp --transport stdio`. | Paste either prompt into an ordinary chat. |
| Other hosts | Use the copyable Agent Skill if the host documents Agent Skills support. Otherwise use local stdio MCP if supported, or call the CLI from an authorized shell. | Paste either prompt into channel, project, or system instructions; if none exist, use the first chat message. |

Host paths above are documented by the respective vendors; the host UIs were not smoke-tested here. The skill folder follows the [Agent Skills specification](https://agentskills.io/specification) and has a manual fallback when neither MCP nor CLI is available.

## Optional: local stdio MCP

From a checkout, use a virtual environment and install `python -m pip install '.[mcp]'`. Configure your MCP host to launch the installed `loopmaster` executable, preferably by absolute path, with `--memory none mcp --transport stdio`. The server supports stdio only; no URL, HTTP listener, or API key is required.

For Claude Code, after replacing the example executable path:

```sh
claude mcp add --transport stdio loopmaster -- /absolute/path/to/loopmaster --memory none mcp --transport stdio
```

See [Claude Code MCP](https://code.claude.com/docs/en/mcp). For Codex, add this to your chosen configuration as described in [Codex MCP](https://developers.openai.com/codex/mcp):

```toml
[mcp_servers.loopmaster]
command = "/absolute/path/to/loopmaster"
args = ["--memory", "none", "mcp", "--transport", "stdio"]
```

For Cursor, add a server to project `.cursor/mcp.json` (merge with other servers if present):

```json
{
  "mcpServers": {
    "loopmaster": {
      "command": "/absolute/path/to/loopmaster",
      "args": ["--memory", "none", "mcp", "--transport", "stdio"]
    }
  }
}
```

Once connected, test `loop_advise` with a sample from [BotMaking.md](../BotMaking.md#4-smoke-test--만든-뒤-확인). Ask for advice, not execution. The server exposes `loop_advise`, `loop_record_outcome`, `loop_correct`, `loop_framework_defaults`, and `loop_review_queue`. The Engram backend also exposes `loop_memory_search` and `loop_concept_propose` (proposals only). Approval/rejection is done by a human through the local CLI, not MCP. To opt in to memory, replace `--memory none` with `--memory engram --scope example-project` before `mcp`; see the [memory guide](memory.md).

## 한국어 안내

별도 설치 없이 [한국어 프롬프트](../integrations/prompts/system-prompt.ko.md)를 채널·프로젝트 지침이나 첫 메시지에 붙여 넣으세요. 스킬을 지원하는 호스트에서는 위 표의 경로에 `skills/loopmaster/` 폴더 전체를 복사합니다. MCP를 쓰려면 위 예시처럼 로컬 실행 파일을 stdio로 연결하세요. Grok Bot에서는 `--memory engram --scope <scope> mcp --transport stdio`로 등록한 stdio MCP 커넥터 실행을 확인했습니다. OpenBot의 로컬 stdio MCP 연결은 확인하지 않았습니다.
