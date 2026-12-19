# rattle-scan

Find contracts that look strong but say nothing.

Anthropic's [Rattle](https://github.com/anthropics/rattle) makes the
contract the thing you trust: `requires` states what the caller must
guarantee, `ensures` states what the function promises, and a checker
verifies the proof. That only works if the contract actually says
something. `ensures { result is not None }` proves beautifully and
guarantees almost nothing.

rattle-scan is a dependency-free Python CLI and GitHub Action that
scans contract/spec markdown and Python contract decorators for weak
contracts, scores each file out of 100, and gates CI on the score.

## What it flags

| Rule | Severity | Meaning |
| --- | --- | --- |
| `trivial-ensures` / `trivial-requires` | error | Clause is trivially true: `True`, `result is not None`, `len(result) > 0`, `isinstance(result, T)` alone, "it works" |
| `sensitive-missing-requires` | error | Parser/auth/money-named function or contract with no precondition on untrusted input |
| `missing-requires` / `missing-ensures` | error/warning | Contract states one side only |
| `empty-section` | error | Requires/Ensures/Assumptions heading present, content empty |
| `todo-in-proof` | error | TODO/FIXME/admit/sorry placeholder left in a proof |
| `missing-assumptions` | warning | No Assumptions section; environment assumptions unstated |
| `missing-failure-modes` | warning | Nothing says what gets rejected |
| `missing-rejection` | warning | Sensitive contract never states rejection of invalid input |
| `vague-ensures` | warning | "Works correctly and securely" with no bound or named value |
| `ensures-weaker-than-requires` | warning | Ensures barely mentions what requires names |
| `todo-in-contract` | warning | Placeholder left in a contract |
| `trivial-ensures-line` | info | One trivial line among real guarantees |

Scoring: each file starts at 100, errors deduct 25, warnings 12,
info 5. The overall score is the mean across scanned contract files.

## Usage

```sh
pip install rattle-scan   # or run from a checkout: python -m rattle_scan

rattle-scan contracts/                  # scan a directory, gate at 70
rattle-scan specs/auth-contract.md      # scan one file
rattle-scan . --fail-under 85           # stricter gate
rattle-scan . --fail-under 0            # report only, never fail
rattle-scan . --json                    # machine-readable report
rattle-scan . --allow-empty             # pass when no contracts found
```

Exit codes: `0` score meets the gate, `1` below `--fail-under`,
`2` usage error or no contract files found. An empty scan fails by
default, because scanning nothing proves nothing.

Markdown contracts are files under `contracts/`, `specs/` or
`proofs/`, files named like a contract/spec, or any markdown with
Requires/Ensures headings or `**Requires:**` labels. Python files are
checked when a function carries `@requires`/`@ensures`/`@contract`
decorators, docstring `Requires:`/`Ensures:` sections, or a
trust-boundary name (parse, auth, token, pay, transfer, verify, ...).

## GitHub Action

```yaml
- uses: gsing120/rattle-scan@v1
  with:
    path: contracts/
    fail-under: "70"
```

## Example

Weak contract in, findings out:

```text
contracts/auth-contract.md: score 0/100
  contracts/auth-contract.md:1 [ERROR] missing-requires: contract has no requires section; a reader cannot tell what is required
  contracts/auth-contract.md:1 [ERROR] sensitive-missing-requires: contract is named like a trust boundary (parser/auth/money) but states no precondition on untrusted input
  contracts/auth-contract.md:3 [WARNING] vague-ensures: ensures relies on vague words (correctly, securely) with no bound, comparison or named value to check against
  contracts/auth-contract.md:5 [INFO] trivial-ensures-line: one ensures line is trivially true and adds no guarantee
rattle-scan: 3 contract file(s), 21 finding(s), score 0/100 (gate 70) FAIL
```

## Honest limits

- Heuristics only. rattle-scan flags contracts that say too little;
  it does not prove any contract true, and a 100/100 contract can
  still be wrong. Rattle itself is a research preview, not security
  audited, with known holes; nothing here changes that.
- Naming is a proxy. Sensitive-name detection catches `parse_upload`
  and misses a boundary function named `handle`. Rename evasion is
  trivial; this is a tripwire for honest teams and AI-generated
  contracts, not an adversary-proof audit.
- Trivial-clause detection covers common shapes (`True`, not-None,
  non-empty, type-only). A cleverly padded trivial clause, or a
  strong-sounding clause about the wrong quantity, will pass.
- The weaker-than-requires check compares named quantities, so a
  contract that paraphrases with synonyms can false-positive, and
  one that repeats the names without constraining them can pass.
- Python and markdown only. No Rattle `.rt`/`.antt` parsing yet;
  that is a good-first-issue, not a hidden feature.
- Not affiliated with Anthropic. Rattle is theirs; the weak-contract
  problem is everyone's.

## The rattle-* family

- [rattle-kit](https://github.com/gsing120/rattle-kit): contract-first Rattle project scaffold and templates
- [rattle-ensures](https://github.com/gsing120/rattle-ensures): requires/ensures contracts for Python today
- [rattle-gate](https://github.com/gsing120/rattle-gate): CI gate for security-sensitive PRs
- [skill-scan](https://github.com/gsing120/skill-scan): safety scanner for agent skills

MIT licensed. Rule contributions welcome, see CONTRIBUTING.md.
