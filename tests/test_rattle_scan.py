import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from rattle_scan.cli import main
from rattle_scan.scanner import scan_path

FIXTURES = Path(__file__).parent / "fixtures"


def rules(report):
    return {f.rule for f in report.findings}


class StrongFixtureTest(unittest.TestCase):
    def test_strong_contracts_score_100(self):
        report = scan_path(FIXTURES / "strong")
        self.assertEqual(len(report.files), 2)
        self.assertEqual(report.score, 100)
        self.assertEqual(report.findings, [])


class WeakFixtureTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = scan_path(FIXTURES / "weak")
        cls.rules = rules(cls.report)

    def test_weak_contracts_score_low(self):
        self.assertEqual(len(self.report.files), 3)
        self.assertLess(self.report.score, 70)

    def test_missing_sections_flagged(self):
        self.assertIn("missing-requires", self.rules)
        self.assertIn("missing-assumptions", self.rules)
        self.assertIn("missing-failure-modes", self.rules)
        self.assertIn("empty-section", self.rules)

    def test_trivial_ensures_flagged_in_markdown_and_python(self):
        trivial = [f for f in self.report.findings if f.rule == "trivial-ensures"]
        files = {f.file for f in trivial}
        self.assertIn("proofs/payment-proof.md", files)
        self.assertIn("handlers.py", files)

    def test_sensitive_missing_requires(self):
        self.assertIn("sensitive-missing-requires", self.rules)

    def test_todo_in_proof_is_error(self):
        todo = [f for f in self.report.findings if f.rule == "todo-in-proof"]
        self.assertTrue(todo)
        self.assertTrue(all(f.severity == "error" for f in todo))

    def test_vague_and_weaker_ensures(self):
        self.assertIn("vague-ensures", self.rules)
        self.assertIn("ensures-weaker-than-requires", self.rules)
        self.assertIn("missing-rejection", self.rules)

    def test_findings_have_line_numbers(self):
        self.assertTrue(all(f.line >= 1 for f in self.report.findings))


class CliTest(unittest.TestCase):
    def run_cli(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_gate_pass_and_fail(self):
        code, out, _ = self.run_cli([str(FIXTURES / "strong")])
        self.assertEqual(code, 0)
        self.assertIn("score 100/100", out)
        code, out, _ = self.run_cli([str(FIXTURES / "weak")])
        self.assertEqual(code, 1)
        self.assertIn("FAIL", out)

    def test_fail_under_zero_reports_without_gating(self):
        code, _, _ = self.run_cli([str(FIXTURES / "weak"), "--fail-under", "0"])
        self.assertEqual(code, 0)

    def test_json_output(self):
        code, out, _ = self.run_cli([str(FIXTURES / "weak"), "--json"])
        self.assertEqual(code, 1)
        payload = json.loads(out)
        self.assertEqual(payload["files_scanned"], 3)
        self.assertFalse(payload["passed"])
        self.assertTrue(payload["findings"])
        self.assertIn("score", payload["files"][0])

    def test_json_gate_matches_exit_code_at_boundary(self):
        for fixture, threshold, expected_code in (("strong", 100, 0), ("weak", 0, 0), ("weak", 100, 1)):
            with self.subTest(fixture=fixture, threshold=threshold):
                code, out, err = self.run_cli(
                    [str(FIXTURES / fixture), "--json", "--fail-under", str(threshold)]
                )
                report = json.loads(out)
                self.assertEqual(code, expected_code)
                self.assertEqual(err, "")
                self.assertEqual(report["fail_under"], threshold)
                self.assertIs(report["passed"], code == 0)
                self.assertEqual(report["files_scanned"], len(report["files"]))
                self.assertNotIn("error", report)

    def test_json_empty_scan_distinguishes_error_from_explicit_opt_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "README.md").write_text("# Just a readme\n")
            code, out, err = self.run_cli([tmp, "--json"])
            self.assertEqual((code, err), (2, ""))
            rejected = json.loads(out)
            self.assertEqual(rejected["error"], "no contract files found")
            self.assertEqual(rejected["files_scanned"], 0)
            self.assertNotIn("passed", rejected)

            code, out, err = self.run_cli([tmp, "--json", "--allow-empty"])
            self.assertEqual((code, err), (0, ""))
            allowed = json.loads(out)
            self.assertIs(allowed["passed"], True)
            self.assertNotIn("error", allowed)
            self.assertEqual(allowed["files"], [])
            self.assertEqual(allowed["findings"], [])

    def test_empty_scan_exits_2_unless_allowed(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "README.md").write_text("# Just a readme\n")
            code, _, err = self.run_cli([tmp])
            self.assertEqual(code, 2)
            self.assertIn("no contract files", err)
            code, out, _ = self.run_cli([tmp, "--allow-empty"])
            self.assertEqual(code, 0)
            self.assertIn("0 contract file(s)", out)

    def test_missing_path_exits_2(self):
        code, _, _ = self.run_cli(["/nonexistent/rattle-scan-path"])
        self.assertEqual(code, 2)


class InlineContractTest(unittest.TestCase):
    def scan_text(self, name, text):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
            return scan_path(Path(tmp))

    def test_label_style_contract(self):
        report = self.scan_text(
            "contracts/thing.md",
            "# Thing\n\n**Requires:** `x` is a positive integer.\n\n"
            "**Ensures:** the result equals `x` plus 1 and is positive.\n\n"
            "**Assumptions:** integers do not overflow.\n\n"
            "**Failure modes:** non-integer `x` is rejected with an error.\n",
        )
        self.assertEqual(report.score, 100)

    def test_non_contract_markdown_skipped(self):
        report = self.scan_text("README.md", "# Hello\n\nNo contracts here.\n")
        self.assertEqual(report.files, [])
        self.assertEqual(report.skipped, 1)

    def test_python_trivial_requires_and_len_ensures(self):
        report = self.scan_text(
            "mod.py",
            "def requires(fn):\n    return fn\n\n"
            "def ensures(fn):\n    return fn\n\n"
            "@requires(lambda data: True)\n"
            "@ensures(lambda result: len(result) > 0)\n"
            "def decode_payload(data):\n    return data\n",
        )
        found = rules(report)
        self.assertIn("trivial-requires", found)
        self.assertIn("trivial-ensures", found)


if __name__ == "__main__":
    unittest.main()
