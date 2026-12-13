import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from verifier_preflight import audit, main


def fixture():
    return {
        "masses": ["1", "1", "1"],
        "unknowns": ["x"],
        "box": {"x": ["0", "1"]},
        "period": ["6", "7"],
        "initial_conditions": {"source": "synthetic"},
        "normalisation": {"scale": "synthetic"},
        "symmetry": {"source": "synthetic"},
        "result": "certified",
        "krawczyk": {"claimed": "inside"},
    }


def expected_fixture():
    return {
        "masses": ["1", "1", "1"],
        "period": ["6", "7"],
        "box": {"x": ["0", "1"]},
    }


class PreflightTests(unittest.TestCase):
    def test_self_reported_proof_never_accepted(self):
        result = audit(fixture())
        self.assertEqual(result["input_audit"], "passed")
        self.assertEqual(result["proof"], "not_verified")

    def test_invalid_mass_period_box(self):
        for key, value in [
            ("masses", ["1", "-1", "1"]),
            ("masses", "111"),
            ("period", ["-1", "0"]),
            ("period", ["1/0", "2"]),
            ("box", {"x": ["1", "0"]}),
        ]:
            data = fixture()
            data[key] = value
            with self.assertRaises(ValueError):
                audit(data)

    def test_corrupted_mass_period_box_rejected_against_expected(self):
        expected = expected_fixture()
        result = audit(fixture(), expected=expected)
        self.assertEqual(result["input_audit"], "passed")
        self.assertEqual(result["proof"], "not_verified")
        for key, value in [
            ("masses", ["1", "2", "1"]),
            ("period", ["60", "70"]),
            ("box", {"x": ["10", "11"]}),
        ]:
            data = fixture()
            data[key] = value
            with self.assertRaises(ValueError):
                audit(data, expected=expected)

    def test_float_inputs_rejected(self):
        data = fixture()
        data["period"] = [6.0, 7.0]
        with self.assertRaises(ValueError):
            audit(data)

    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            cert_path = tmp / "cert.json"
            exp_path = tmp / "expected.json"
            bad_path = tmp / "bad.json"
            cert_path.write_text(json.dumps(fixture()), encoding="utf-8")
            exp_path.write_text(json.dumps(expected_fixture()), encoding="utf-8")
            bad = fixture()
            bad["masses"] = ["1", "2", "1"]
            bad_path.write_text(json.dumps(bad), encoding="utf-8")
            buf_ok = io.StringIO()
            with contextlib.redirect_stdout(buf_ok):
                rc_ok = main([str(cert_path), "--expected", str(exp_path)])
            self.assertEqual(rc_ok, 2)
            self.assertEqual(json.loads(buf_ok.getvalue())["input_audit"], "passed")
            buf_bad = io.StringIO()
            with contextlib.redirect_stdout(buf_bad):
                rc_bad = main([str(bad_path), "--expected", str(exp_path)])
            self.assertEqual(rc_bad, 1)
            self.assertEqual(json.loads(buf_bad.getvalue())["input_audit"], "rejected")


if __name__ == "__main__":
    unittest.main()
