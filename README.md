# ward

Agent-first multi-agent configuration provisioning CLI for Claude Code, Codex and Antigravity.

Ward aims to turn commented TOML into local agent configuration. Agents inspect and propose changes. A human approves a specific plan before any managed file changes.

Phase 0 explores feasibility. No provisioning command is ready for use.

## Intended workflow

1. Validate declarations and inspect unsupported settings.
2. Review drift and import changes worth keeping.
3. Review a fresh diff and approve its digest.
4. Apply that exact plan with backups.

Ward runs locally. Remote deployment, runtime management and general skill distribution are out of scope.

MIT licensed.
