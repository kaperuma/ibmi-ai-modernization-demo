# Requirements: Order Pricing Service

Generated from the approved rules in `spec/rules.yaml` (source: legacy
program ORDPRCR). Written in EARS notation for spec-driven development.

## Requirement 1: Customer validation (R1)
**User story:** As order entry, I want unknown customers rejected so that no order is priced for a customer we cannot bill.

- WHEN the customer number is not found THE SYSTEM SHALL return status `R` with reason `CUSTOMER_NOT_FOUND`, net value 0, no warehouse and no ship date.

## Requirement 2: Volume discount (R2)
- WHEN quantity is 500 or more THE SYSTEM SHALL apply an 8% discount.
- WHEN quantity is 100 to 499 THE SYSTEM SHALL apply a 5% discount.
- WHEN quantity is below 100 THE SYSTEM SHALL apply no discount.

## Requirement 3: Net value (R3)
- THE SYSTEM SHALL compute net value as quantity x unit price x (1 - discount), rounded half-up to 2 decimals, matching RPG `EVAL(H)`.

## Requirement 4: Credit control (R4, R5)
- WHEN the customer hold flag is `H` THE SYSTEM SHALL return status `H` with reason `CUST_HOLD`.
- WHEN the customer is not on hold AND balance due + net value is greater than the credit limit THE SYSTEM SHALL return status `H` with reason `CREDIT_LIMIT`.
- WHEN balance due + net value equals the credit limit THE SYSTEM SHALL accept the order.

## Requirement 5: Warehouse routing (R6)
- WHEN priority is `R` THE SYSTEM SHALL route the order to warehouse `P2`.
- WHEN priority is not `R` THE SYSTEM SHALL use the customer's default warehouse.

## Requirement 6: Ship date (R7)
- WHEN the order time is after 14:00:00 THE SYSTEM SHALL set the ship date to the next calendar day.
- WHEN the order time is 14:00:00 or earlier THE SYSTEM SHALL set the ship date to the order date.
- WHEN the ship date falls on Saturday or Sunday THE SYSTEM SHALL move it to the following Monday.

## Requirement 7: Functional equivalence
- THE SYSTEM SHALL produce the same status, reason, net value, warehouse and ship date as the legacy program for every case in `tests/golden_cases.json`.
