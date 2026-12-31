# Memory, review, and privacy

LoopMaster does not persist advice or corrections by default. The no-memory backend still recommends classifications, stopping rules, verification, and approval gates. Outcome and correction requests in this mode are not saved. Prompt-only hosts can apply a correction within the current conversation; watch for separate chat history or memory settings in your host.

## Enable local memory

Select a unique scope for each project or channel. Use the same scope when querying or updating a recommendation from that project. Explicit `--memory` wins over `LOOPMASTER_MEMORY`, then `config.json`, then the `none` default. Use `--memory none` to override an existing opt-in for an individual command.

```sh
loopmaster --memory engram --scope example-project memory status
loopmaster --memory engram --scope example-project advise "Find primary sources for a report" --json
```

For a persistent preference, put `{"memory": "engram"}` in `config.json` in LoopMaster's data directory:

| Environment | Default data directory |
| --- | --- |
| macOS | `~/Library/Application Support/LoopMaster` |
| Windows with `LOCALAPPDATA` set | `%LOCALAPPDATA%\LoopMaster` |
| Other | `$XDG_DATA_HOME/loopmaster` or `~/.local/share/loopmaster` |

Set `LOOPMASTER_HOME` to override the directory. Keep it out of repositories and directories shared with other users. Scope is logical separation, not an authorization boundary against other programs or users who can read the same files. Third-party plugins can register with the `loopmaster.memory` entry-point group; review their storage and network behavior before opting in.

## Facts and schema

Engram memory stores two different kinds of change. The knowledge graph holds facts: a recommendation, an outcome, or a correction instance. Those facts can be recorded through the review flow after a human or trusted local operator acts. The ontology is the schema of kinds and relations, such as splitting or merging concepts. Schema changes stay proposals only. `loop_concept_propose` records a split or merge for later human approval and does not apply it. Maintenance, retrieval, and untrusted agent text never rewrite the schema on their own.

## Record and review

Replace `REC_ID` with the recommendation ID from `advise`. Replace `REVIEW_ID` with the review item ID returned by `review list` (these are different IDs).

```sh
loopmaster --memory engram --scope example-project outcome --id REC_ID --result success --human-minutes 5 --met-goal yes
loopmaster --memory engram --scope example-project correct --id REC_ID --verdict refine --note "Verify claims against the original papers."
loopmaster --memory engram --scope example-project review list
loopmaster --memory engram --scope example-project review approve --id REVIEW_ID
# To decline a pending item instead:
loopmaster --memory engram --scope example-project review reject --id REVIEW_ID
```

Agent or external text is not trusted operator feedback and is not automatically applied. Review pending items locally. Neither review nor memory can remove a required explicit human approval gate. An approved memory change is not approval to execute an irreversible task.

## Maintenance

Preview maintenance using `--dry-run`. Review the result before opting in to a recurring job. `maintain` services only the named scope; it is not a loop/task runner.

```sh
loopmaster --memory engram --scope example-project maintain --dry-run
```

Example crontab line (not installed; substitute an absolute executable path):

```cron
15 3 * * * /absolute/path/to/loopmaster --memory engram --scope example-project maintain
```

If you set `LOOPMASTER_HOME` in your interactive shell, also set it in the cron environment to use the same store. Optional RDF export (`export-rdf --out FILE`) and validation (`validate FILE`) require `'.[rdf]'` for the RDF workflow; review exports before sharing. RDF output can contain scoped task and feedback data.

Avoid sending secrets or sensitive data to any agent or memory backend. Secret filtering is best-effort and is not a substitute for sanitizing text beforehand. LoopMaster does not control your host's logs, retention, or network access.
