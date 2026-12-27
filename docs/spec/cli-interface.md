# Agent interface · draft v1

`ward COMMAND --json` writes one UTF-8 JSON object plus newline to stdout. Logs go to stderr. Optional `--request -` reads one JSON object with `config` (TOML path), `profile` and command options using snake_case. Reject unknown or duplicate options across input and flags. Redact secrets in every channel.

```json
{"version":1,"command":"validate","ok":true,"data":{"valid":true},"diagnostics":[{"severity":"warning","code":"unsupported","target":"claude","path":"profiles.work.reasoning_effort","message":"Preference omitted"}]}
```

On failure set `ok=false`, `data=null` and include an error diagnostic. Codes are stable, messages are for people. Optional diagnostic fields include file, line, target, path and recovery reference.

| Command | Success data | Behavior |
| --- | --- | --- |
| validate | `valid: true` | Check inheritance, types and target coverage (UC-01) |
| diff | `changes: Change[], plan_hash: string` | Read-only preview including removals (UC-02). `apply --dry-run` aliases diff |
| import (pull) | `patch: string, unresolved: string[]` | Proposed TOML patch and unmatched native paths (UC-03) |
| apply --plan-hash HEX | `plan_hash: string, written: string[], backups: string[]` | Require independent approval and 64 lowercase hex digits (UC-04) |
| schema | `commands: object, model: object, targets: object, mappings: object[]` | JSON Schemas and coverage matrix (UC-07) |
| skill | `name: string, markdown: string` | Print bundled usage instructions (UC-08) |
| mcp --json | `tools: string[], transport: "stdio"` | Describe server (UC-08). Bare `ward mcp` serves MCP JSON-RPC over stdio with validate, diff, import and schema returning the same envelopes |

Each Change includes target, path, operation (create, replace or delete), redacted patch and nullable before/after SHA-256 digests. A successful diff can contain changes. Warnings never authorize skipped constraints.

| Exit | Meaning |
| --- | --- |
| 0 | Success including warnings or empty diff |
| 1 | Internal failure |
| 2 | Usage or request shape |
| 3 | Invalid declarations, cycle or unsupported constraint |
| 4 | I/O or native parse failure |
| 5 | Missing approval, stale plan or unresolved drift |
| 6 | Write failed, inspect recovery diagnostics |

See the [approval protocol](architecture.md#approval-boundary). The Phase 0 converter has a separate experimental interface.
