"""Customer lookup. IBM i CUSMAS stays the system of record; during
coexistence its rows are replicated to DynamoDB, e.g. with an IBM i CDC tool
such as AWS Mainframe Modernization data replication with Precisely (AWS DMS
does not support Db2 for i as a source)."""
from __future__ import annotations

import json
import os
import pathlib
from decimal import Decimal
from typing import Optional, Protocol

from service.pricing import Customer


class CustomerRepository(Protocol):
    def get(self, number: str) -> Optional[Customer]: ...


def _to_customer(row: dict) -> Customer:
    return Customer(
        number=row["CMCUST"],
        name=row["CMNAME"],
        credit_limit=Decimal(str(row["CMCRLM"])),
        balance_due=Decimal(str(row["CMBAL"])),
        hold_flag=row.get("CMHOLD", "").strip(),
        default_warehouse=row["CMWHSE"],
    )


class InMemoryCustomerRepository:
    """Loads synthetic CUSMAS rows from JSON. Used by tests and local runs."""

    def __init__(self, path: pathlib.Path):
        rows = json.loads(path.read_text())
        self._rows = {r["CMCUST"]: _to_customer(r) for r in rows}

    def get(self, number: str) -> Optional[Customer]:
        return self._rows.get(number)


class DynamoCustomerRepository:
    """Reads the replicated customer master from DynamoDB."""

    def __init__(self, table_name: Optional[str] = None):
        import boto3  # imported lazily so unit tests need no AWS SDK

        self._table = boto3.resource("dynamodb").Table(
            table_name or os.environ["CUSTOMER_TABLE"]
        )

    def get(self, number: str) -> Optional[Customer]:
        item = self._table.get_item(Key={"CMCUST": number}).get("Item")
        return _to_customer(item) if item else None
