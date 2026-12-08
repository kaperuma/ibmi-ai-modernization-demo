"""Functional equivalence: the modern service must reproduce the legacy
program's outputs for every golden case, through the same JSON contract
the API exposes."""
import json
import pathlib

import pytest

from service.handler import lambda_handler, parse_request, result_to_json
from service.pricing import price_order
from service.repository import InMemoryCustomerRepository

HERE = pathlib.Path(__file__).parent
GOLDEN = json.loads((HERE / "golden_cases.json").read_text())["cases"]
REPO = InMemoryCustomerRepository(HERE / "fixtures" / "cusmas.json")


@pytest.mark.parametrize("case", GOLDEN, ids=[c["id"] for c in GOLDEN])
def test_matches_legacy_output(case):
    req = parse_request(case["input"])
    actual = result_to_json(price_order(req, REPO.get(req.customer_number)))
    assert actual == case["expected"], case["note"]


@pytest.mark.parametrize("case", GOLDEN, ids=[c["id"] for c in GOLDEN])
def test_lambda_returns_same_result(case):
    event = {"body": json.dumps(case["input"])}
    resp = lambda_handler(event, None, repo=REPO)
    assert resp["statusCode"] == 200
    assert json.loads(resp["body"]) == case["expected"]


def test_bad_request_is_rejected():
    resp = lambda_handler({"body": json.dumps({"quantity": 5})}, None, repo=REPO)
    assert resp["statusCode"] == 400


def test_bankers_rounding_would_break_equivalence():
    """Documents why ROUND_HALF_UP is required: Python's default
    half-to-even rounding changes GC-08 from 9.79 to 9.78."""
    from decimal import ROUND_HALF_EVEN, Decimal

    raw = Decimal("100") * Decimal("0.103") * Decimal("0.95")
    assert raw.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN) == Decimal("9.78")
    gc08 = next(c for c in GOLDEN if c["id"] == "GC-08")
    assert gc08["expected"]["net_value"] == "9.79"
