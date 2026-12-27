# Phase 0 · Blood feasibility

**Conditional Go for Phase 1 read-only validation and diff.** Pin 0.0.25 and test on native runners. Keep apply disabled until independent approval, recovery, target semantics and secure file handling have separate proofs. The [design](../spec/architecture.md), [CLI](../spec/cli-interface.md) and [catalog](../spec/target-schema-catalog.md) remain proposals.

## Environment and reproduction

Debian 13 arm64, Clang 19. [Blood](https://blood-lang.org/) is early pre-alpha. The [0.0.25 release](https://github.com/anomalyco/blood/releases/tag/v0.0.25) also lists Linux x86_64, macOS arm64 and Windows x86_64. Only Linux arm64 was exercised. Check CPU features before distribution (Linux x86-64-v3, Arm dot product by default, try `BLOOD_CPU=generic` for older Arm).

```sh
sudo apt-get install --no-install-recommends clang lld libc6-dev
(
  set -e
  installer=$(mktemp)
  trap 'rm -f "$installer"' EXIT
  curl -fsSL https://raw.githubusercontent.com/anomalyco/blood/427981f4d5a53da52eaa1f70b75170bd23c2de46/tools/install/install.sh -o "$installer"
  # Inspect the installer before running. It checks the release SHA-256 sums.
  sh "$installer" --version 0.0.25
)
export PATH="$HOME/.blood/bin:$PATH"
blood --version
cd spike
blood pkg fetch
time blood check
blood lint
time blood test --engine native
time blood build
./wardprobe --json example.toml
./wardprobe --toml example.toml
python3 verify.py
```

Python 3.11+ is only for independent verification. Keep the package cache writable and consistent between fetch and build. Switching cache roots without fetching gave `error: package.lock: official dependency toml is not cached (missing or invalid workspace receipt); run blood pkg fetch`.

## Five gates

| Gate | Observations | Result |
| --- | --- | --- |
| Toolchain | `blood 0.0.25 (#39b35b9a, store vintage #e480e909)`. A `blood new wardprobe` starter built in 1.213 s and printed `hello from wardprobe`. | Pass |
| Native CLI | `file wardprobe` reported an AArch64 ELF PIE, dynamically linked. One executable using `std.os.args`, `std.sys.Stdio` and a u8 result. `verify.py` printed `5 CLI cases passed`. | Pass |
| Config I/O | `std.sys.Fs.read_text` and official `toml` 0.1.0 via `blood pkg add toml`. JSON and formatted TOML parsed independently to the same nested table, boolean and array. The TOML comment survived. | Pass for sample |
| Virtual FS | `blood test --engine native` reported `executed=1 passed=1 failed=0`. The test provides `std.sys.MemFs` to a function declaring `needs { std.sys.Fs }`, writes and rereads a copy and checks missing input. No host fixture required. | Pass |
| Iteration and decision | First converter build after checks/tests 3.211 s. After renaming a local variable, check 0.087 s, unchanged check 0.016 s, rebuild 0.341 s and native test 0.315 s. `blood lint` reported zero findings. Single wall-clock samples with cached dependencies. | Pass |

## Scope and failures

`--json example.toml` emitted `{"agent":{"enabled":true,"names":["one","two"]}}`. Both success modes exit 0. No arguments, `--json main.blood` and `--json absent` gave JSON errors `usage` (2), `toml` (3) and `input` (4). This converter prints to stdout. It does no provisioning.

The native test also checks `std.json.encode`. In a separate starter, `blood pkg add yaml` installed 0.1.0 and `test "yaml smoke" { let _ = yaml.parse("name: ward")? }` passed alongside the starter test. YAML is outside Ward's input contract.

The [TOML package](https://github.com/anomalyco/blood/tree/v0.0.25/pkg/toml) supplies parsing, JSON conversion and formatting with three calls. No custom parser needed. Formatting existing source leaves fresh document generation unproven. A custom emitter would need key escaping, nested tables, arrays and numeric tests. With `n=inf` and `d=2000-01-01` on separate lines the untagged encoder produced `{"n":"inf","d":"2000-01-01"}`. Reject unsupported types before conversion to avoid ambiguous imports.

- Before installing Clang, `blood build` failed with `error: native link failed for wardprobe.main -> wardprobe` and `could not start clang`. Installing the prerequisites above resolved it.
- `blood test --engine vm` returned `refused wardprobe.in-memory conversion: host effects require native execution` (zero executed). Use native execution even with the in-memory provider.
- `blood fmt` returned `unknown command 'fmt'` and `formatting is not implemented yet`. Use lint and manual review.

Next, exercise fresh TOML generation and round trips with quoted keys, cross-check native rule behavior and benchmark a larger fixture before expanding the implementation.
