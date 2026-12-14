# Design: Order Pricing Service

## Target architecture (phased coexistence)

```
Order channel ──► API Gateway ──► Lambda (pricing.price_order)
                                     │
                                     ▼
                         DynamoDB  Customers table
                                     ▲
                 CDC / nightly sync  │
IBM i  CUSMAS (system of record) ────┘
```

- IBM i remains the system of record for customer master data during
  coexistence. Customer data is replicated to DynamoDB (for example with
  an IBM i change data capture tool such as AWS Mainframe Modernization
  data replication with Precisely, or a scheduled sync). AWS DMS does not
  support Db2 for i as a source.
- The pricing logic is a pure function with no AWS dependencies, so it is
  unit-tested in isolation and can be validated against legacy outputs.
- The legacy program keeps running in parallel until the equivalence
  suite and a production parallel run agree.

## Precision decisions
- All money uses Python `Decimal`, never `float`, to mirror packed decimal.
- Rounding uses `ROUND_HALF_UP` to match `EVAL(H)`; Python's default
  banker's rounding would change results (see golden case GC-08).
- Legacy `*LOVAL` ship date and blank warehouse map to `null` in JSON.

## Components
| Module | Responsibility |
| --- | --- |
| `service/pricing.py` | Business rules R1 to R7 |
| `service/repository.py` | Customer lookup (in-memory or DynamoDB) |
| `service/handler.py` | API Gateway event in, JSON out |
| `template.yaml` | AWS SAM: Lambda, HTTP API, DynamoDB table |
