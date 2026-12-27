# Target schema catalog · draft v1

User scope with default roots. Paths identify potential destinations. Enroll files separately after testing a specific client version and its precedence rules.

| Target | Files and references |
| --- | --- |
| Claude Code | [Settings](https://code.claude.com/docs/en/settings) in `~/.claude/settings.json`. Exclude `~/.claude.json` because it mixes user MCP definitions with account and trust state. |
| Codex | [Configuration](https://developers.openai.com/codex/config-reference/) in `~/.codex/config.toml` and [rules](https://developers.openai.com/codex/rules/) in `~/.codex/rules/ward.rules`. Other rule files stay external. |
| Antigravity | Candidate [settings](https://antigravity.google/docs/settings/) path `~/.gemini/config/config.json` requires client verification. [Personal customizations](https://antigravity.google/docs/customization-discovery/) use `~/.gemini/config/mcp_config.json` and `~/.gemini/config/hooks.json`. |

## Candidate projection

| Ward intent | Claude Code | Codex | Antigravity |
| --- | --- | --- | --- |
| deny command (constraint) | `permissions.deny` for proven tool matches | `prefix_rule` with `decision="forbidden"` for matching outside-sandbox prefixes | Block pending verification |
| `required_isolation` (constraint) | Block unless the requested isolation is verified for every affected tool | Block unless the effective mode enforces the full requirement | Block pending verification |
| sandbox (preference) | `sandbox.enabled` for boolean intent | `sandbox_mode` for matching modes | Omit |
| reasoning_effort | Omit pending model mapping | `model_reasoning_effort` for supported values | Omit |
| mcp (stdio) | Omit at user scope | `mcp_servers.<id>` | `mcpServers.<id>` candidate in MCP file |
| hooks (optional) | `hooks` by event | Omit | Verify event schema in hooks file |

A `sandbox` preference cannot weaken or satisfy `required_isolation` on its own. Reject conflicting settings during validation.

Unverified candidates behave as unsupported. Omit with diagnostics for preferences. Block for constraints. For example an unconditional ban on a command cannot be implemented by a rule limited to outside-sandbox execution. Reject the plan even if the prefix matches.

Only invert entries whose target version, type and scope map uniquely back to Ward. Import plain server command and argument arrays only after validation. Flag shell wrappers, embedded credentials and arbitrary rule expressions for review. Test each adapter with native fixtures, conflicting project policies and a second render that produces no diff.
