# Agent interface · draft v1

`ward COMMAND --json` writes one UTF-8 JSON object plus newline to stdout. Logs go to stderr. Optional `--request -` reads one JSON object with `config` (TOML path), `profile` and command options using snake_case. Reject unknown or duplicate options across input and flags. Redact secrets in every channel.

```json
{"version":1,"command":"validate","ok":true,"data":{"valid":true},"diagnostics":[{"severity":"warning","code":"unsupported","target":"claude","path":"profiles.work.reasoning_effort","message":"Preference omitted"}]}
```

On failure set `ok=false`, `data=null` and include an error diagnostic. Codes are stable, messages are for people. Optional diagnostic fields include file, line, target, path and recovery reference.

| Command | Success data | Behavior |
| --- | --- | --- |
| validate | `valid: true` | Check inheritance, types and target coverage (UC-01) |
| diff | `changes: Change[], accepted_deletions: string[], plan_hash: string` | Read-only preview including removals (UC-02). `apply --dry-run` aliases diff |
| import (pull) | `patch: string, unresolved: string[]` | Proposed TOML patch and unmatched native paths (UC-03) |
| apply --plan-hash HEX | `plan_hash: string, written: string[], backups: string[]` | Require independent approval and 64 lowercase hex digits (UC-04) |
| recover | `restored: string[], pending: false` | Protected executor only. Roll back an interrupted transaction under lock. With no pending journal, return an empty list |
| schema | `commands: object, model: object, targets: object, mappings: object[]` | JSON Schemas and coverage matrix (UC-07) |
| skill | `name: string, markdown: string` | Print bundled usage instructions (UC-08) |
| mcp --json | `tools: string[], transport: "stdio"` | Describe server (UC-08). `ward mcp --config-root DIR` serves MCP JSON-RPC over stdio with validate, diff, import and schema returning the same envelopes |

Each Change includes target, path, operation (create, replace or delete), redacted patch and nullable before/after SHA-256 digests. A successful diff can contain changes. Warnings never authorize skipped constraints.

## MCP file access

Require a trusted operator to supply `--config-root DIR` at server startup. Pin that directory for the session. Every MCP `config` path must be relative to it. Reject absolute paths, traversal outside the root and symlinks in any component before reading. Apply the same boundary to nested includes. Requests cannot change the root.

## Drift review

When diff or apply would discard unresolved local entries, return exit 5 with `data=null` and one `unresolved_drift` diagnostic per entry. Include target, file, native path, redacted removal preview and a `deletion_id` bound to the target, destination, current file digest and exact entry. Issue no plan hash and write nothing.

Import the entries into declarations or explicitly accept their removal. For example, pass the following object to `ward diff --json --request -` with the IDs from the diagnostics.

```json
{"config":"ward.toml","profile":"work","accepted_deletions":["<deletion_id>"]}
```

The array defaults to empty. Reject duplicate IDs as usage errors and stale or unknown IDs with exit 5. Recompute drift from disk. Only when all entries are resolved may diff return a hash. Include the sorted accepted IDs in the response and hashed plan. Pass the same request to `ward apply --json --request - --plan-hash HEX`. A changed set invalidates the plan. Removal acknowledgments never replace independent approval or bypass constraints.

## Exit codes

| Exit | Meaning |
| --- | --- |
| 0 | Success including warnings or empty diff |
| 1 | Internal failure |
| 2 | Usage or request shape |
| 3 | Invalid declarations, cycle or unsupported constraint |
| 4 | I/O or native parse failure |
| 5 | Missing approval, stale plan or unresolved drift |
| 6 | Write failed with no recovery pending, inspect diagnostics |
| 7 | Recovery required. Block apply before consuming approval if a journal is pending. Return 7 for incomplete rollback or recovery and include a recovery reference |

See the [approval protocol](architecture.md#approval-boundary) and [recovery sequence](architecture.md#apply-and-recovery). The Phase 0 converter has a separate experimental interface.
