# AgentAgora v0.8.4 (working name)

## v0.8.4 — Reliability and recovery

Automatic routing keeps operational follow-ups (e.g. `done`, `finito`, `dammi comando C`) with the last agent when its response indicates a procedure. Explicit mentions and selected modes retain priority. Silence is not a failure: configurable `idle_thresholds_seconds` (60, 180, 300) only change the status display. Existing deadlines and technical timeouts remain. A persistent checkpoint in SQLite enables explicit recovery or transfer after Stop, failure, or restart. Recovery uses a read-only turn to inspect context and propose the next step, not automatic command replay. No additional CLI calls for monitoring. CLI sandbox and external tool restrictions still apply. Parallel recovery tracks the last started agent, not a full set of independent checkpoints.

## v0.8.3 — Copy controls and exclusive listener

Completed Markdown code blocks now have a language label and copy button. Agent replies can be copied as rendered plain text. The server binds exclusively before opening projects; a second instance on the same port exits without changing project data.


## v0.8.2 — Polling recovery hotfix

State polling no longer scans the filesystem or reads/renders SQLite data under the orchestration lock. A background file index refreshes every five seconds when polled and skips dependency/cache directories. A busy lock returns HTTP 503 promptly; the browser retries and clears stale polling errors on recovery. Existing databases and configuration are unchanged. Stop the old server before replacing application files; preserve projects and config.json. Active CLI work may be interrupted by restarting.


A local, human-moderated conversation workspace for Claude Code and OpenAI Codex. Discuss ideas, review files, or collaborate on code with two independent agents, using sequential or parallel analysis and a time budget instead of a fixed number of rounds.

## No direct inference API integration

The application launches the official local CLI executables. It does not call provider inference APIs directly, require API keys, implement OAuth, or read or store provider tokens. The clients still communicate with their respective remote services. Account plans, quotas, extra usage charges, provider configuration and terms apply. This is not a guarantee of free or unlimited inference. In particular, Anthropic restricts third-party routing of certain subscription credentials; do not use or distribute this integration for such accounts unless permitted. See [Anthropic legal and compliance](https://code.claude.com/docs/en/legal-and-compliance) and [OpenAI Codex documentation](https://developers.openai.com/codex/). This project is independent and not endorsed by either provider.

## Quick start

1. Install Python 3.10+ and, if installing the CLIs via npm, Node.js/npm. Clone or extract the repository.
2. Run `setup.bat` on Windows or `bash setup.sh` on Linux/macOS. It checks both clients and offers installation of missing official npm packages with confirmation. This modifies global npm packages only with your consent.
3. Where permitted, authenticate independently in your terminal using `claude auth login` and `codex login`. Select the intended account. Use `claude auth status`, `codex login status` and `/status` inside each CLI to verify the identity and plan. Do not enter credentials in AgentAgora. The setup assistant never logs out accounts or switches them automatically.
4. Run `start.bat` or `bash start.sh`. The launcher creates a virtual environment and installs dependencies. Open http://127.0.0.1:10765. Use **Setup CLI** in the sidebar to refresh detected versions and authentication methods. These checks do not invoke model inference and cannot guarantee billing mode or eligibility.
5. For a cost-free UI test set `"mock": true` in `config.json` before startup. For authorized real CLI usage set `"mock": false`.

## Features

- Persistent projects with isolated histories, attachments and output directories (not a security sandbox).
- Per-message routing: automatic, single agent, sequential discussion, independent parallel analysis, or annotation only.
- Mentions: `@gpt`, `@claude`, `@all`. Explicit recipients take precedence except annotation mode.
- Time budget or absolute deadline, concluding phase, five-minute default grace period, manual stop.
- Markdown, streaming events, file uploads/downloads, Enter to send, Shift+Enter for newline.

## Configuration and upgrades

Keep your existing `config.json` when upgrading, along with `projects/`, `data/`, `workspace/` and `.venv/`. Stop the server and back up your files before replacing source files. Default port 10765. `development` grants requested write permissions and `web` controls requested web access; actual CLI and MCP permissions may differ. Use `development: false` for discussion and avoid untrusted files with write-enabled agents. Configuration is global. One active discussion at a time.

The launcher strips selected API-key and provider environment variables from subprocesses without changing system settings. Other credential sources, CLI configuration and MCP servers may still affect billing or permissions. Verify them independently. Local project data and CLI logs may contain sensitive content; do not commit them. Agents can send relevant content to remote providers. Do not expose the HTTP server to other hosts. See [Italian documentation](README.it.md) for the detailed routing and timing behavior.

## v0.7.1 — Setup hotfix

The setup status check now shares the authenticated chat request helper. Missing or stale session tokens produce HTTP 401 instead of a misleading HTTP 404. The backend version appears in the header and startup console. The setup dialog is opened automatically only for an unconfigured empty chat; existing conversations are not interrupted. Use Setup CLI for manual checks. If a browser tab belongs to a previous server session, reload it after restarting. HTTP client disconnects are handled without an unnecessary traceback.

## Tests

`python -m unittest -v` runs offline regression tests. Real provider login, streaming, Windows process termination and billing are not covered by offline tests.

## License and name

MIT license for project source, not third-party clients. AgentAgora is a provisional name; no trademark clearance is claimed.

## v0.8 — Decision Graph and shared memory

Open **Decision Graph** in the header to explore claims, hypotheses, challenges, evidence, revisions and proposed decisions. Each node references its originating message and agent. Click a node to inspect links and sources, jump to the original message, or approve/reject a proposed decision. Review changes are recorded; agent agreement does not imply correctness. Evidence is self-reported and unverified. Export the graph and review history as JSON. When optional live extraction is enabled (`graph_auto: true`), structured blocks are hidden in chat and parsed locally without an extra inference request. The bounded memory of recent nodes (prioritizing approved decisions) and relationships is included in subsequent prompts. Existing conversations are preserved, but historical messages are not automatically backfilled. As of v0.8.1, the on-demand extractor described below also populates the graph from ordinary messages. To see illustrative nodes without calling providers, set `mock: true`, choose a disposable project and send `demo decision graph` to one agent.

### Guarded file access (v0.8)

Both CLIs now start in the selected project's `outputs/` directory, rather than its root. Final artifacts should be written directly in the current directory; links in chat remain project-relative (`outputs/result.zip`). Existing attachments and workspace files remain in place and may be read as `../attachments/` and `../workspace/`. In Development, the requested writable scope is outputs; in Discussion and independent analysis, no writes are requested. The first opening of each existing project migrates the database and resets its CLI session pointers once because the working directory changed; message history and files are preserved. Provider-specific session context from before the migration is not automatically resumed.

`guarded_tools` defaults to `true`, even if absent from an old config. Claude is launched with a limited built-in tool set and a PreToolUse hook checking resolved file paths, disallowing shell and other tools and blocking writes outside outputs. Web tools are conditional on `web`. Codex requests `workspace-write` or `read-only`, no approvals and no additional configured writable roots. Hash checks detect changes to selected application source/configuration files at turn end and stop the discussion. These checks are **not a security boundary or proof of OS isolation**; external tools, hooks, plugins, CLI configuration and native sandbox behavior may differ. The app does not set Windows ACLs, create a separate OS user, or guarantee that agents cannot access or change other files. Do not execute untrusted tasks on a sensitive host. For strong isolation, use a dedicated VM or restricted OS account and verified permissions; do not grant the agents access to application sources or other projects. `guarded_tools: false` restores Claude's extended tool selection in Development at increased risk, not a recommended default. The hook and real Codex sandbox must be validated on the target Windows installation.

## v0.8.1 — On-demand Decision Graph
Open Decision Graph, choose GPT or Claude, and click Generate / update. The first run reads the full SQLite conversation, not just the recent context window. Subsequent runs process new messages; Reanalyze all merges results without deleting reviews. Exact duplicate titles for the same source message and type are reused; semantic duplicates may remain. Each extraction uses a fresh read-only CLI session, not the existing chat session. No separate inference API integration. Extraction consumes subscription usage. Stop cancels extraction; completed batches remain and retry rescans unfinished history. Alternatively send `@gpt genera il decision graph` or `@claude genera il decision graph`. Automatic extraction in ordinary chat is off by default (`graph_auto: false`). Mock mode returns an empty extraction; use real CLI for meaningful results. Evidence remains unverified.
