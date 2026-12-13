"""Independent input audit only. This program cannot accept an orbit proof."""
import argparse
from fractions import Fraction
import json
from pathlib import Path


def number(value):
    if not isinstance(value, str):
        raise ValueError("proof inputs must be rational strings")
    try:
        return Fraction(value)
    except ZeroDivisionError as exc:
        raise ValueError("rational string has zero denominator") from exc


def interval(value):
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError("expected two endpoints")
    lo, hi = number(value[0]), number(value[1])
    if lo >= hi:
        raise ValueError("interval must have nonempty interior")
    return lo, hi


def _parse_masses(value):
    if not isinstance(value, list) or len(value) != 3:
        raise ValueError("three positive masses required")
    parsed = [number(x) for x in value]
    if any(x <= 0 for x in parsed):
        raise ValueError("three positive masses required")
    return parsed


def _check_expected(parsed_masses, period_bounds, parsed_box, names, expected):
    if not isinstance(expected, dict):
        raise ValueError("expected values must be an object")
    if "masses" in expected:
        if parsed_masses != _parse_masses(expected["masses"]):
            raise ValueError("masses do not match trusted expected values")
    if "period" in expected:
        elo, ehi = interval(expected["period"])
        if elo <= 0:
            raise ValueError("expected period must be positive")
        plo, phi = period_bounds
        if plo < elo or phi > ehi:
            raise ValueError("period outside trusted expected interval")
    if "box" in expected:
        ebox = expected["box"]
        if not isinstance(ebox, dict) or set(ebox) != set(names):
            raise ValueError("expected box must match unknowns")
        for name in names:
            elo, ehi = interval(ebox[name])
            blo, bhi = parsed_box[name]
            if blo < elo or bhi > ehi:
                raise ValueError(f"box coordinate {name} outside trusted expected interval")


def audit(data, expected=None):
    if not isinstance(data, dict):
        raise ValueError("expected object")
    parsed_masses = _parse_masses(data["masses"])
    names = data["unknowns"]
    if (
        not isinstance(names, list)
        or not names
        or any(not isinstance(x, str) or not x for x in names)
        or len(set(names)) != len(names)
    ):
        raise ValueError("unique unknown names required")
    box = data["box"]
    if not isinstance(box, dict) or set(box) != set(names):
        raise ValueError("box must match unknowns")
    parsed_box = {name: interval(box[name]) for name in names}
    plo, phi = interval(data["period"])
    if plo <= 0:
        raise ValueError("period must be positive")
    for key in ("initial_conditions", "normalisation", "symmetry"):
        if not isinstance(data[key], dict) or not data[key]:
            raise ValueError("missing structured " + key)
    if expected is not None:
        _check_expected(parsed_masses, (plo, phi), parsed_box, names, expected)
    return {
        "input_audit": "passed",
        "proof": "not_verified",
        "reason": "Independent rigorous flow and derivative integration are not implemented.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("certificate")
    parser.add_argument(
        "--expected",
        help="Optional JSON file with trusted expected masses, period, and box bounds.",
    )
    args = parser.parse_args(argv)
    try:
        data = json.loads(Path(args.certificate).read_text(encoding="utf-8"))
        expected = None
        if args.expected is not None:
            expected = json.loads(Path(args.expected).read_text(encoding="utf-8"))
        result = audit(data, expected=expected)
    except (ValueError, KeyError, TypeError, OSError) as error:
        print(json.dumps({"input_audit": "rejected", "proof": "not_verified", "reason": str(error)}))
        return 1
    print(json.dumps(result))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
