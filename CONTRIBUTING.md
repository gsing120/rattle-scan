# Contributing

The best first contribution is a new rule. Each rule is small on purpose.

1. Add the check to `rattle_scan/scanner.py` with a rule id, a
   severity, and a message that says what is missing, not just that
   something matched.
2. Add or extend a fixture under `tests/fixtures/weak/` showing the
   weak pattern, and make sure `tests/fixtures/strong/` still scores
   100. A rule that flags the strong fixture will be asked to narrow.
3. Add a test asserting the rule fires, with the right line number.
4. Open a PR. One rule per PR keeps review fast.

## Good first issues

- Rule: parse Rattle `.rt` files for `requires { true }` and
  `ensures { true }` clauses.
- Rule: AnTT `admit`/`sorry`/`axiom` placeholders in `.antt` proofs.
- Rule: ensures that restates the function name ("parses the input")
  without naming a result property.
- Rule: requires with no bound on input size for parser contracts.
- Rule: money contract with no rounding or currency statement.
- Rule: auth contract with no expiry or replay statement.
- Scanner: TypeScript `// requires:` / `// ensures:` comment contracts.
- Scanner: Rust doc-comment contract sections.
- Config: per-rule severity overrides in a `rattle-scan.toml`.
- Output: SARIF format so findings land in GitHub code scanning.

## Ground rules

- No overselling. rattle-scan is heuristics; README and messages
  must never claim a contract is proved, correct or safe.
- False positives on honest contracts are bugs. Include the contract
  that scored low but should not have in your report.
- Dependency-free Python, standard library only.
