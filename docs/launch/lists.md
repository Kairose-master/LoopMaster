# DRAFT — curated list entries

Do not open pull requests, issues, or web forms until the owner reviews this file. Formats were checked on 2026-12-31 against each list's public contributing docs. Recheck the live README before submitting.

LoopMaster is a local stdio MCP server plus an Agent Skill. It is not a remote hosted MCP endpoint.

## punkpeye/awesome-mcp-servers

- List: https://github.com/punkpeye/awesome-mcp-servers
- Contributing: https://github.com/punkpeye/awesome-mcp-servers/blob/main/CONTRIBUTING.md
- How to submit: fork, edit `README.md`, open a pull request. Keep alphabetical order, one server per line.
- Extra requirement: the pull request must include a backlink to a Glama listing at https://glama.ai/mcp/servers. Create that listing first; this draft does not invent a Glama URL.
- Suggested category: Coding Agents (`### 🤖 Coding Agents`)
- Entry:

```markdown
- [Kairose-master/LoopMaster](https://github.com/Kairose-master/LoopMaster) 🐍 🏠 🍎 🪟 🐧 - Local stdio MCP advisor that classifies a task as loop, plan once, or never loop, and returns stop rules plus a separate verification plan.
```

Add the Glama badge on that line only after a real listing exists, matching neighboring entries.

## wong2/awesome-mcp-servers (mcpservers.org)

- List: https://github.com/wong2/awesome-mcp-servers
- Submit form: https://mcpservers.org/submit
- How to submit: the README says pull requests are not accepted. Use the website form.
- Form fields observed in public write-ups: server name, category, short description, repository URL, optional registry name, remote-connections checkbox, contact email. Prefer the free plan unless the owner chooses otherwise.
- Draft field values:
  - Server Name: `LoopMaster`
  - Category: Development, or Memory if Development is unavailable
  - Short Description: `Local stdio MCP advisor for loop / plan-once / never-loop decisions, with stop rules and separate verification.`
  - Repository: `https://github.com/Kairose-master/LoopMaster`
  - Remote connections: no
- README display format used by the list:

```markdown
- **[LoopMaster](https://github.com/Kairose-master/LoopMaster)** - Local stdio MCP advisor for loop / plan-once / never-loop decisions, with stop rules and separate verification.
```

## VoltAgent/awesome-agent-skills

- List: https://github.com/VoltAgent/awesome-agent-skills
- Contributing: https://github.com/VoltAgent/awesome-agent-skills/blob/main/CONTRIBUTING.md
- How to submit: pull request adding one line at the end of a Community Skills subcategory. PR title: `Add skill: author/skill-name`
- Requirements include a public skill, docs, author prefix, a description of 10 words or fewer, and **real community usage**. The contributing guide says brand-new skills are not accepted. Wait until the skill has users.
- Suggested category: Community Skills → Development and Testing, or Context Engineering
- Entry:

```markdown
- **[Kairose-master/loopmaster](https://github.com/Kairose-master/LoopMaster/tree/main/skills/loopmaster)** - Advises loop, plan-once, or never-loop decisions
```

Word count of the description: 6.

## heilcheng/awesome-agent-skills (Agent Skill Index)

- List: https://github.com/heilcheng/awesome-agent-skills
- Contributing: https://github.com/heilcheng/awesome-agent-skills/blob/main/CONTRIBUTING.md
- How to submit: pull request only, not an issue. Append one line to an existing Community Skills category.
- Requirements: public repo with `SKILL.md`, at least 20 stars, older than 14 days, not already listed.
- The LoopMaster repo was created on 2026-12-31 and does not yet meet the age or star gate. Wait.
- Entry:

```markdown
- [Kairose-master/LoopMaster](https://github.com/Kairose-master/LoopMaster) - Agent Skill and MCP advisor for loop, plan-once, and never-loop decisions
```

Keep the description under 100 characters.

## hesreallyhim/awesome-claude-code

- List: https://github.com/hesreallyhim/awesome-claude-code
- Contributing: https://github.com/hesreallyhim/awesome-claude-code/blob/main/CONTRIBUTING.md
- How to submit: web UI issue form only: https://github.com/hesreallyhim/awesome-claude-code/issues/new?template=recommend-resource.yml
- Do not open a pull request. Do not submit with `gh`. Recommendations must be created by a human.
- Ground rules: the resource must be at least 14 days old with later commits, **or** have at least 100 stars. One recommendation at a time. Descriptions are one line, no sales pitch, no emoji.
- Wait until the age or star gate is met.
- Draft form fields:
  - Display Name: `LoopMaster`
  - Category: pick the closest existing category on the form, likely tooling or workflow
  - Primary Link: `https://github.com/Kairose-master/LoopMaster`
  - Author Name: `Jinu Jang`
  - Author Link: `https://github.com/Kairose-master`
  - Description: `Advises Claude Code whether a task should loop, be planned once, or never loop, with stop rules.`

## RoggeOhta/awesome-codex-cli

- List: https://github.com/RoggeOhta/awesome-codex-cli
- Contributing: https://github.com/RoggeOhta/awesome-codex-cli/blob/main/CONTRIBUTING.md
- How to submit: resource-suggestion issue, or a pull request that edits `README.md`
- Requirements: explicit Codex CLI setup in the upstream README, recent maintenance, generally at least 10 stars, one factual sentence, canonical GitHub URL, star badge
- LoopMaster documents Codex skill and MCP setup in `README.md` and `docs/hosts.md`. The star gate is not met yet.
- Entry:

```markdown
- [Kairose-master/LoopMaster](https://github.com/Kairose-master/LoopMaster) - Advises Codex whether a task should loop, be planned once, or never loop, with stop rules and a separate verification plan. ![GitHub stars](https://img.shields.io/github/stars/Kairose-master/LoopMaster?style=flat-square)
```

## Lists checked and not drafted as LoopMaster entries

- https://github.com/punkpeye/awesome-mcp-clients — clients only; LoopMaster is a server.
- https://github.com/PatrickJS/awesome-cursorrules — `.mdc` Cursor rules, not Agent Skills or MCP servers.
- https://github.com/composio-community/awesome-codex-skills — copies skill folders into the list repo rather than linking out; skip unless the owner wants to vendor the skill there.
