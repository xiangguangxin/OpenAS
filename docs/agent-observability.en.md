# Agent activity and runtime audit

[中文](agent-observability.md)

Python workflows now derive live activity and post-run audit from one normalized activity journal. Inspect the current stage and observed tools during execution, then review MCP calls, injected skills, patch paths and reported token usage. Existing host checks, verifier and delivery receipt remain the acceptance authority.

## Use

Run the existing `codex-team.py` command without new flags. Open `activity.html` in the run output, or follow the link from `report.html`. Graph nodes have individual pages; graph-wide aggregation is not implemented.

The page reloads every two seconds while running and updates the active-operation elapsed counter every second. Automatic reload stops on completion/interruption. No frontend framework, web server, external telemetry service or additional model call is required.

| File | Purpose |
| --- | --- |
| `activity.html` | Status, role/stage, active operations, plan counts, tokens, MCP summary, skills and recent timeline |
| `audit.json` | Full structured summary, coverage, per-invocation/stage usage and patch paths |
| `activity-events.jsonl` | Append-only normalized records with version, sequence, UTC time, type, source and data |
| `events.jsonl` | Existing host stage/check journal; semantics unchanged |
| `report.html` | Existing acceptance receipt with activity/audit links |

## What the page means

The activity card displays the last observed operation and supports multiple concurrent tools. Progress shows completed stage executions and reused stages, not an overall completion percentage. A client's todo counts are separate, explicitly model-reported plans; their text is not collected. Operations show commands, MCP, search, patches and host checks, with statuses and observation timestamps. Skills identify exactly the text injected by the host, using skill ID, SHA-256, phase and invocation number. The timeline displays the latest 60 records, with the full journal available separately.

Sources distinguish `host`, `client` and `model_reported`. A plan is not execution evidence. No internal reasoning is displayed. With no active tool, the page waits for the next event rather than claiming the model is thinking. Last-update time remains visible. A process killed before recording interruption may leave a stale running state; page reload and elapsed time are not liveness heartbeats.

## Current coverage

| Question | Implemented | Limits |
| --- | --- | --- |
| Files read | `file_reads=not_observed`; injected skills recorded separately | Shell strings and file snapshots cannot prove reads |
| Files changed | Codex `file_change` paths/status plus existing scope snapshots | Patch events do not cover every write; failed patches are not successful changes |
| MCP calls | Native server/tool/status and observed-call aggregation by item ID | Server-internal accesses, other clients and external processes are not covered |
| Skills used | Skills injected for tiered tasks and research-design stages, with content hashes | Injection does not prove compliance or capture other client-loaded skills |
| Tokens | Completed-turn usage recorded per invocation/phase and summed | Running, failed, unsupported or unreported calls can be absent; unknown values are null, not zero |
| Sensitive access | `sensitive_access=not_evaluated`; `policy_enforcement=not_implemented` | Never concludes no sensitive access or safety certification |

Total tokens are input plus output. Cached input and reasoning output are subsets, not extra tokens. Optional missing fields remain null. Cost stays null without reliable model pricing and complete usage. Overall usage coverage remains partial/unavailable. All built-in Codex requests now enable JSON events. Other backends retain host telemetry and explicitly lack native-client coverage.

Optional memory harvesting and later learning, standalone Claude plugins, JS host templates, Praxis and other processes are outside this audit. Reused stages do not create new invocations or double-count usage. Older runs without activity journals start recording at resume without inventing historical events.

## Events and privacy

The new projection excludes command text, MCP arguments/results/error bodies, search queries, assistant messages, reasoning and todo text. Server/tool names and paths are still potentially sensitive metadata. Existing prompts and raw stdout/stderr can contain source or secrets and are not automatically redacted by this feature. Review all evidence before sharing.

The adapter follows stdout JSONL and parses complete lines bounded to 1 MiB. Unparsed records increment a diagnostic count without copying their content. Protocol changes require adapter validation. Local processes can forge files; these are not tamper-proof logs.

Each journal record is flushed/fsynced. JSON and HTML summaries are replaced atomically but not in one transaction. Resume replays the activity journal; damaged/truncated records are preserved and rejected. Activity never replaces checkpoint validation or expands permissions. Unpaired operations become unknown after invocation end or interruption, not successful.

Native schema references: [Codex items](https://github.com/openai/codex/blob/main/sdk/typescript/src/items.ts), [Codex events](https://github.com/openai/codex/blob/main/sdk/typescript/src/events.ts). The installed client must support `exec --json`. New tests use synthetic event fixtures and a real local child process; they do not certify real model/MCP behavior or every client version.

## Planned extensions, not implemented

| Extension | Required evidence |
| --- | --- |
| File-read auditing | Capture normalized path, operation, result and correlated call at a client file-tool or OS boundary; declare shell/child-process coverage |
| MCP proxy and other clients | Correlate request/response IDs, server/tool, duration and failure class; redact before persistence |
| Sensitive-data/access policies | Independently configured authorization and detection rules; distinguish attempts, allow/deny and actual execution. A scan finding is not proof of disclosure |
| Budgets and costs | Reliable model identity, pricing version, currency and billing rules; distinguish budget warnings from enforcement |
| Full product UI | Filtering, search, graph-wide aggregation and streaming using this event contract; retention, access control and verifiable integrity |

Future adapters must distinguish attempted access, policy rejection, actual reads, inclusion in model context and transmission to external services. Retain unknown states and prove collection coverage before strengthening conclusions.
