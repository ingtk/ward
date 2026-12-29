"""Independent Phase 1 contract tests. Run after blood build."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import tomllib


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def snapshot():
    return {p: p.read_bytes() for p in home.rglob("*") if p.is_file()}


def run(cmd, status=0, *flags, request=None, target_home=None):
    args = ["./ward", cmd, "--json", *flags]
    if request is not None:
        args.extend(["--request", "-"])
    proc = subprocess.run(args, input=request, text=True, capture_output=True,
                          env=dict(os.environ, WARD_HOME=target_home or str(home)))
    assert proc.returncode == status, (args, proc.returncode, proc.stdout, proc.stderr)
    reply = json.loads(proc.stdout)
    assert proc.stdout.endswith("\n") and proc.stdout.count("\n") == 1
    assert reply["version"] == 1 and reply["command"] == cmd
    assert reply["ok"] is (status == 0)
    if status:
        assert reply["data"] is None and reply["diagnostics"]
        assert "plan_hash" not in proc.stdout
    assert "TOP_SECRET" not in proc.stdout + proc.stderr
    assert snapshot() == original
    return reply


def check(text, status=3):
    config.write_text(text)
    return run("validate", status, "--config", str(config))


def preview(ids=(), status=0):
    return run("diff", status, request=canonical(dict(config=str(config), accepted_deletions=ids)))


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    home = root / "home"
    native = home / ".codex/config.toml"
    rules = home / ".codex/rules/ward.rules"
    rules.parent.mkdir(parents=True)
    native.write_text('local="TOP_SECRET"\nother=true\n')
    rules.write_text("custom_rule()\n")
    config = root / "ward.toml"
    original = snapshot()
    fixture = subprocess.check_output(
        ["blood", "test", "--engine", "native", "--show-output", "-k", "codex fixture"],
        text=True, stderr=subprocess.STDOUT)
    body = json.loads(re.search(r"FIXTURE=(.*)", fixture)[1])
    assert tomllib.loads(body) == {"mcp_servers": {"a.b": {
        "command": "tool", "args": ['a"b', "c\\d"], "enabled": True, "env": {"x y": "z"}}}}
    print("tomllib round trip passed")
    schema = run("schema")["data"]
    assert set(schema) == {"commands", "targets", "model", "mappings"}
    assert len(schema["mappings"]) == 18
    apply = schema["commands"]["apply"]
    assert apply["type"] == "object" and apply["additionalProperties"] is False
    assert apply["properties"] == schema["commands"]["diff"]["properties"]
    assert "--dry-run" in apply["description"]
    profile = "[profiles.default]\n"
    ag = profile + "targets=['antigravity']\n"
    for line in ["sandbox='read_only'", "reasoning_effort='max'"]:
        check(ag + line)
    for line in ["targets=['invalid']", "targets=['codex','codex']", "required_isolation=true"]:
        config.write_text(ag + "[profiles.other]\n" + line)
        run("validate", 3, "--config", str(config), "--profile", "default")
    check(ag + "sandbox='read-only'\nreasoning_effort='high'", 0)
    for alias in ["missing/../home", "./home"]:
        run("diff", 4, "--config", str(config), target_home=f"{root}/{alias}")
    for line in ["deny=['Bash(ls)']", "required_isolation=true", "oops=1",
                 "extends='default'", "sandbox=false\nrequired_isolation=true"]:
        check(ag + line)
    for value in ["inf", "nan", "2001-02-03", "12:00:00", "9007199254740992"]:
        check(ag + "sandbox=" + value)
    sub = root / "sub"
    sub.mkdir()
    (sub / "base").write_text(ag)
    (root / "link").symlink_to(sub)
    (root / "file").symlink_to(sub / "base")
    for path in ["../escape", "link/base", "file", "link/../file", "ward.toml"]:
        check(f"include=['{path}']")
    check("include=['sub/base']", 0)
    check("include=['absent']", 4)
    run("validate", 2, "--config", str(config), request='{"config":"dup"}')
    for raw in ["{}", '{"extra":1}', '{"profile":"a","profile":"b"}', '[]', '{}{}']:
        run("apply" if raw == "{}" else "validate", 2, request=raw)
    text = profile + "targets=['codex','claude']\nreasoning_effort='high'\n#1"
    valid = check(text, 0)
    assert valid["data"] == {"valid": True}
    warning, = valid["diagnostics"]
    assert warning["severity"] == "warning" and warning["code"] == "unsupported"
    assert warning["target"] == "claude" and warning["path"] == "profiles.default.reasoning_effort"
    print("schema, validate, symlinks and request errors passed")
    blocked = preview(status=5)
    ids = sorted(d["deletion_id"] for d in blocked["diagnostics"] if d["code"] == "unresolved_drift")
    assert len(ids) == 3
    preview(ids[:1], 5)
    preview(ids + ["stale"], 5)
    preview(ids * 2, 2)
    first = preview(ids[::-1])["data"]
    assert first == preview(ids)["data"] and first["accepted_deletions"] == ids
    alias = run("apply", 0, "--dry-run", request=canonical(dict(config=str(config), accepted_deletions=ids)))
    assert first == alias["data"]
    digest = first["plan_hash"]
    assert re.fullmatch("[0-9a-f]{64}", digest)
    changes = first["changes"]
    assert [c["operation"] for c in changes] == ["create", "replace", "delete"]
    assert changes[1]["after_sha256"] == sha('"model_reasoning_effort" = "high"' + "\n")
    files = []
    for c in changes:
        dest = Path(c["path"])
        assert c["before_sha256"] == (sha(dest.read_text()) if dest.exists() else None)
        files.append([str(dest), c["target"], c["operation"], c["before_sha256"],
                      c["after_sha256"], dest.stat().st_mode if dest.exists() else 0])
    plan = dict(accepted_deletions=ids, catalog=1, files=files,
                inputs=[sha(canonical(str(config)) + sha(text))], profile="default",
                targets=["codex", "claude"], version=1, warnings=[warning])
    assert digest == sha(canonical(plan)), (digest, plan)
    config.write_text(text[:-1] + "2")
    changed = preview(ids)["data"]["plan_hash"]
    assert digest != changed
    print(f"repeat and independent SHA-256 passed {digest} -> {changed}")
    assert snapshot() == original
    print("drift review, dry run and target byte preservation passed")

    # Exercise separate preimages without mutating the enrolled fixtures.
    for index, (contents, status) in enumerate([
        ("bad=[", 4), ('local="changed"\nother=true\n', 5),
        ('"model_reasoning_effort" = "high"\n', 0),
    ]):
        home = root / f"fixture{index}"
        (home / ".codex").mkdir(parents=True)
        (home / ".codex/config.toml").write_text(contents)
        (home / ".claude").mkdir()
        (home / ".claude/settings.json").write_text("{}\n")
        original = snapshot()
        result = preview(ids if status == 5 else [], status)
        if not status:
            assert result["data"]["changes"] == []
    print("parse failure, stale IDs and clean second render passed")

    config.write_text("""
[profiles.default]
targets = ["claude"]
sandbox = false
deny = ["Bash(cat)"]
[profiles.default.hooks]
PreToolUse = [{hooks=[{type="command",command="new"}]}]
[profiles.tools]
targets = ["codex"]
sandbox = "workspace-write"
reasoning_effort = "high"
[profiles.tools.mcp."a.b"]
command = "new"
enabled = false
args = ["new"]
env = {FOO="new"}
""")
    claude = home / ".claude/settings.json"
    codex = home / ".codex/config.toml"
    settings = {"sandbox": {"enabled": True}, "permissions": {"deny": ["Bash(ls)"]},
                "hooks": {"PreToolUse": [{"hooks": [{"type": "command", "command": "old"}]}]}}
    claude.write_text(canonical(settings))
    server = """sandbox_mode = "read-only"
model_reasoning_effort = "medium"
[mcp_servers."a.b"]
command = "old"
enabled = true
args = ["old"]
env = {FOO="old"}
"""
    codex.write_text(server)
    original = snapshot()
    for name in ["default", "tools"]:
        data = run("diff", 0, "--config", str(config), "--profile", name)["data"]
        assert data["accepted_deletions"] == [] and re.fullmatch("[0-9a-f]{64}", data["plan_hash"])
        change, = data["changes"]
        assert change["operation"] == "replace"
    settings["sandbox"] = {"enabled": "true", "local": True}
    settings["permissions"]["deny"] = ["Read(*)"]
    settings["hooks"]["PreToolUse"][0]["hooks"][0]["local"] = True
    settings["hooks"]["LocalEvent"] = []
    claude.write_text(canonical(settings))
    codex.write_text(server + 'local = "TOP_SECRET"\n[mcp_servers.local]\ncommand="local"\n')
    original = snapshot()
    for name, expected in [("default", 5), ("tools", 2)]:
        reply = run("diff", 5, "--config", str(config), "--profile", name)
        assert sum(d["code"] == "unresolved_drift" for d in reply["diagnostics"]) == expected
    print("managed updates and ambiguous native entries passed")
