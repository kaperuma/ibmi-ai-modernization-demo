"""Traceability: every approved business rule must be exercised by at least
one golden case, and every golden case must point to approved rules."""
import json
import pathlib

import yaml

ROOT = pathlib.Path(__file__).parent.parent
RULES = {r["id"] for r in yaml.safe_load((ROOT / "spec" / "rules.yaml").read_text())["rules"]}
CASES = json.loads((ROOT / "tests" / "golden_cases.json").read_text())["cases"]


def test_every_rule_has_a_golden_case():
    covered = {rule for case in CASES for rule in case["rules"]}
    assert RULES - covered == set(), f"rules with no golden case: {RULES - covered}"


def test_golden_cases_reference_known_rules():
    for case in CASES:
        unknown = set(case["rules"]) - RULES
        assert not unknown, f"{case['id']} references unknown rules {unknown}"


def test_rule_source_lines_exist_in_legacy_program():
    rpg_lines = (ROOT / "legacy" / "QRPGLESRC" / "ORDPRCR.rpgle").read_text().splitlines()
    rules = yaml.safe_load((ROOT / "spec" / "rules.yaml").read_text())["rules"]
    for rule in rules:
        for n in rule["source_lines"]:
            assert 1 <= n <= len(rpg_lines), f"{rule['id']} cites missing line {n}"
            assert rpg_lines[n - 1].strip(), f"{rule['id']} cites blank line {n}"
