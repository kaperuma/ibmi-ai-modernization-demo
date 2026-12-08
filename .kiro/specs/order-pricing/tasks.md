# Tasks: Order Pricing Service

- [x] 1. Extract business rules from ORDPRCR with AI and get expert approval (`spec/rules.yaml`)
- [x] 2. Capture golden cases covering every rule and edge case (`tests/golden_cases.json`)
- [x] 3. Implement rules R1 to R7 as a pure function (`service/pricing.py`)
- [x] 4. Add customer repository with in-memory and DynamoDB implementations
- [x] 5. Add Lambda handler and SAM template
- [x] 6. Equivalence suite: every golden case matches; every rule covered
- [ ] 7. Replace hand-traced golden cases with outputs captured from an IBM i parallel run
- [ ] 8. Confirm open question on company holidays (rule R7) with the business owner
