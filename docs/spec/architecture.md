# Local provisioning architecture · draft v1

## Three representations

1. People author commented TOML. Resolve `include` fragments in listed order relative to their parent under the configuration root. Resolve each parent-relative path within the pinned root directory and reject symlinks in any path component, including links that would escape the root. Resolve each profile's single `extends` parent before its local keys. Reject cycles with the full path, unknown keys, conflicting fragment definitions and paths escaping the root. Merge tables recursively, replace ordinary arrays and scalars on override, and union denies. Record file and key provenance.
2. Ward validates a typed model of target selection, constraints and preferences. A versioned mapping records coverage, conditions, encoder, inverse and loss for each (field, target) pair.
3. The [catalog](target-schema-catalog.md) describes native paths, grammar and effective scope. Validate rendered bytes against each selected version before planning.

```toml
include = ["base.toml"]

[profiles.work]
extends = "default" # defined in base.toml
targets = ["claude", "codex"]
reasoning_effort = "high"
```

## Two translation stages

First normalize syntax and inheritance into explicit intent. Then project intent independently for each target. A missing, partial or unverified safety mapping stops the entire operation immediately. Never issue a usable hash on failure. Unsupported preferences produce a warning with source, target and reason in both validate and diff. Omit the field. Treat `required_isolation` as a safety constraint even when a similarly named preference exists.

## Drift and ownership

Enroll whole files explicitly. Show additions, changes and deletions against current bytes, including automatically appended rules. Parse native data as inert input. Import proposes a commented TOML patch only for reversible entries. Keep ambiguous or unknown entries in a review list and block replacement until imported or explicitly acknowledged for removal in the plan. Never execute rules, hooks or server commands. After accepting a patch rerun validation and diff. Regenerate all enrolled content deterministically from declarations. Leave unenrolled files untouched.

## Approval boundary

Hash a versioned canonical UTF-8 JSON plan (RFC 8785, SHA-256, lowercase hex). Bind resolved input digests, target and catalog versions, sorted absolute destinations, operations, prior bytes or absence, modes, rendered byte digests, warnings and accepted deletions. Exclude timestamps. Show a redacted preview and highlight permission expansions.

A digest detects changes. Any agent can calculate one. Only a separately protected human-controlled executor may write destinations or record one-use approval bound to that digest. Deny apply without this boundary, including when the agent shares unrestricted write access. Exclude apply and recover from MCP. Never let declarations modify the approval policy.

## Apply and recovery

1. Under an exclusive lock, refuse apply if recovery is pending. Reject links and path substitutions, reconstruct the plan including accepted deletions, and verify the hash and approval. Failed preflight leaves approval unused.
2. Atomically and durably consume the one-use approval before starting the transaction. Any subsequent failure, crash or rollback requires fresh approval to retry apply.
3. Persist private backups of originals and sync staged files alongside destinations. Before each atomic rename or deletion, append and sync a write-ahead intent with the operation, destination, before and after digests (including absence) and backup reference where applicable. Recheck the destination identity and preimage, perform the operation, sync its directory, then append and sync a completion mark. After all operations, persist a transaction commit mark.
4. On failure roll back uncommitted intents in reverse order. After a crash the protected executor runs `ward recover` under the same lock using only the trusted journal. Include intents without completion marks because the mutation may already have occurred. Skip a destination matching its original state. If it matches the planned result, remove a created file or restore the private backup for replace or delete, including original permissions. Stop on unexpected state and report backup references.
5. Sync restored directories and record recovery progress durably so retries are safe. Clear the pending state only after full rollback or durable commit. Recovery cannot resume apply or reuse approval. Atomicity is per file.
