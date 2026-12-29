# ward

Agent-first multi-agent configuration provisioning CLI for Claude Code, Codex and Antigravity.

Ward aims to turn commented TOML into local agent configuration. Agents inspect and propose changes. A human approves a specific plan before any managed file changes.

Phase 1 implements read-only previews. The CLI never writes target files.

## Build and check

Use [Blood 0.0.25 with Clang](docs/spikes/phase0-blood.md) and Python 3.11+ for the independent checks.

```sh
blood pkg fetch
blood check
blood lint
blood test --engine native
blood build
python3 verify.py
./ward schema --json
```

Save this example as `ward.toml`.

```toml
[profiles.default]
targets = ["codex"]
sandbox = "read-only"
reasoning_effort = "high"
deny = ["outside-sandbox:git push"]

[profiles.default.mcp."example.tool"]
command = "example"
args = ["--stdio"]
enabled = true
```

Run `./ward validate --json` and `./ward diff --json`. Use `--config PATH`
and `--profile NAME` to change the defaults. Set `WARD_HOME` to an absolute
fixture directory to preview against a different home. Selecting a target
enrolls its catalog files for the preview. An empty Codex rule set removes
an existing ward.rules file in the plan. See the [request and drift
protocol](docs/spec/cli-interface.md) for deletion acknowledgments.

The example denies an outside-sandbox prefix only. Claude accepts exact
tool matches such as `Bash(ls)` and boolean sandbox preferences. A rule
must be expressible on every selected target. Isolation requirements and
unconditional command bans fail validation. Antigravity has no verified
outputs in this catalog. Unsupported preferences emit warnings. Treat
inputs as trusted local files in a stable directory tree. Parent directory
checks are separate from opening a file and cannot exclude concurrent
substitutions. A plan digest grants no approval.

## Intended workflow

1. Validate declarations and inspect unsupported settings.
2. Review drift and import changes worth keeping.
3. Review a fresh diff and approve its digest.
4. Apply that exact plan with backups.

Ward runs locally. Remote deployment, runtime management and general skill distribution are out of scope.

MIT licensed.
