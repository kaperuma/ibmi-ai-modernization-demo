# IBM i Modernization with AI: Understand → Decide → Verify
[![tests](https://github.com/kaperuma/ibmi-ai-modernization-demo/actions/workflows/tests.yml/badge.svg)](https://github.com/kaperuma/ibmi-ai-modernization-demo/actions/workflows/tests.yml)

A small, end-to-end example of AI-assisted IBM i (AS/400) modernization:

1. **Understand.** AI extracts the business rules from a legacy RPG IV program, and a domain expert reviews and approves them.
2. **Decide.** The approved rules become a spec-driven design for an AWS serverless service that coexists with IBM i.
3. **Verify.** An automated suite proves the new service returns the same results as the legacy program, rule by rule.

> All code and data in this repository are **synthetic**, written for this demo. Nothing here comes from any employer or client system.

## The legacy program

`ORDPRCR` prices an order line, checks credit, chooses a warehouse and promises a ship date. It reads one file, `CUSMAS`.

| Path | What it is |
| --- | --- |
| `legacy/QRPGLESRC/ORDPRCR.rpgle` | ILE RPG IV program (free-form) |
| `legacy/QDDSSRC/CUSMAS.pf` | DDS physical file, keyed by customer |

## How it works

```mermaid
flowchart LR
    A[RPG IV + DDS source] -->|extraction/extract_rules.py<br/>Amazon Bedrock| B[AI draft rules]
    B -->|expert review| C[spec/rules.yaml<br/>approved rules R1-R7]
    C --> D[.kiro/specs<br/>requirements, design, tasks]
    D --> E[service/pricing.py<br/>AWS Lambda]
    C --> F[tests/golden_cases.json<br/>legacy outputs]
    E --> G{Equivalence suite}
    F --> G
    G -->|all match| H[Ready for parallel run]
```

### 1. Understand: AI rule extraction
`extraction/extract_rules.py` sends the numbered RPG source and DDS to a model on Amazon Bedrock with the prompt in `extraction/prompts/extract_rules.md`. The prompt asks for **business rules, not a code summary**, with source line references, edge cases and open questions. It also flags RPG behaviour that a rewrite can silently break: `EVAL(H)` rounding, packed decimals, `*LOVAL` defaults and `>` vs `>=`.

The model output is a draft. The approved version is `spec/rules.yaml`, with seven rules:

| Rule | Business rule |
| --- | --- |
| R1 | Unknown customer is rejected |
| R2 | Volume discount: 5% from 100 units, 8% from 500 |
| R3 | Net value rounded half-up to 2 decimals |
| R4 | Customer on credit hold → order held |
| R5 | Balance + order > credit limit → order held |
| R6 | Rush orders ship from Plant 2 |
| R7 | After 14:00 ships next day; weekends roll to Monday |

### 2. Decide: spec-driven design for coexistence
`.kiro/specs/order-pricing/` holds the requirements (EARS notation), design and task list. IBM i stays the system of record for customer data, which is replicated to DynamoDB. A Lambda function behind API Gateway applies the rules, and both systems run in parallel until results agree.

### 3. Verify: functional equivalence
- `tests/golden_cases.json`: 10 cases with legacy outputs, covering every rule and boundary (exactly 100 and 500 units, exactly at the credit limit, exactly 14:00:00, Friday after cutoff, Saturday orders).
- `tests/test_equivalence.py`: the new service must match every case, both as a function and through the Lambda handler.
- `tests/test_rule_coverage.py`: every approved rule has a golden case, and every rule's cited RPG lines exist.
- One test documents a classic trap: Python's default banker's rounding turns 9.785 into 9.78, while RPG `EVAL(H)` gives 9.79.

```bash
pip install -r requirements-dev.txt
python -m pytest -v
```

## Deploy to AWS (optional)
```bash
sam build && sam deploy --guided
# load the synthetic customers into the CustomerTable output, then:
curl -X POST "$PRICING_API_URL" -H "Content-Type: application/json" \
  -d '{"customer_number":"C1001","unit_price":"12.50","quantity":100,"priority":"N","order_date":"2026-12-08","order_time":"15:30:00"}'
# {"status": "A", "reason": "", "net_value": "1187.50", "warehouse": "P1", "ship_date": "2026-12-09"}
```

Run the extraction yourself (needs Bedrock access):
```bash
export BEDROCK_MODEL_ID=<a model ID or inference profile enabled in your account>
python extraction/extract_rules.py --rpg legacy/QRPGLESRC/ORDPRCR.rpgle \
  --dds legacy/QDDSSRC/CUSMAS.pf --out spec/rules.ai-draft.yaml
```

## What a real engagement adds
- Golden cases captured from an IBM i parallel run, not hand-traced
- Change data capture from Db2 for i (for example AWS Mainframe Modernization data replication with Precisely, or another IBM i CDC tool) instead of a static load. Note: AWS DMS does not support Db2 for i as a source
- Business-owner sign-off on open questions (here: company holidays in R7)
