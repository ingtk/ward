"""Independent CLI oracle. Run after blood build with Python 3.11+."""

import json
from pathlib import Path
import subprocess
import tomllib


def run(code, *args):
    result = subprocess.run(["./wardprobe", *args], capture_output=True)
    assert result.returncode == code, result
    return result.stdout.decode()


expected = tomllib.loads(Path("example.toml").read_text())
assert json.loads(run(0, "--json", "example.toml")) == expected
formatted = run(0, "--toml", "example.toml")
assert "# Sample declaration" in formatted
assert tomllib.loads(formatted) == expected
assert json.loads(run(2)) == {"error": "usage"}
assert json.loads(run(3, "--json", "main.blood")) == {"error": "toml"}
assert json.loads(run(4, "--json", "absent")) == {"error": "input"}
print("5 CLI cases passed")
