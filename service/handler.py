"""AWS Lambda entry point behind API Gateway: POST /orders/price

Request body:
  {"customer_number": "C1001", "unit_price": "12.50", "quantity": 40,
   "priority": "N", "order_date": "2026-12-08", "order_time": "09:15:00"}
"""
from __future__ import annotations

import json
from datetime import date, time
from decimal import Decimal, InvalidOperation

from service.pricing import OrderRequest, price_order
from service.repository import DynamoCustomerRepository

_repo = None


def _repository():
    global _repo
    if _repo is None:
        _repo = DynamoCustomerRepository()
    return _repo


def parse_request(body: dict) -> OrderRequest:
    return OrderRequest(
        customer_number=str(body["customer_number"]),
        unit_price=Decimal(str(body["unit_price"])),
        quantity=int(body["quantity"]),
        priority=str(body.get("priority", "N")),
        order_date=date.fromisoformat(body["order_date"]),
        order_time=time.fromisoformat(body["order_time"]),
    )


def result_to_json(result) -> dict:
    return {
        "status": result.status,
        "reason": result.reason,
        "net_value": f"{result.net_value:.2f}",
        "warehouse": result.warehouse,
        "ship_date": result.ship_date.isoformat() if result.ship_date else None,
    }


def lambda_handler(event, context, repo=None):
    try:
        req = parse_request(json.loads(event.get("body") or "{}"))
    except (KeyError, ValueError, InvalidOperation) as exc:
        return {"statusCode": 400, "body": json.dumps({"error": f"bad request: {exc}"})}

    customer = (repo or _repository()).get(req.customer_number)
    result = price_order(req, customer)
    return {
        "statusCode": 200,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(result_to_json(result)),
    }
