# PhysicsIQ Demo Video Script

**Target Length:** 8 - 12 minutes
**Format:** Screen recording with on-screen text captions (record in parts, stitch together)
**Required Elements (Spec Section 12.4 + Bonus Section 11):**
1. docker-compose up --build
2. CRUD - Create (POST) & Edge Cases
3. CRUD - Read (GET) & Edge Cases
4. CRUD - Update (PUT) & Delete (DELETE) & Edge Cases
5. POST /validate (BLOCKED)
6. POST /validate (SAFE_TO_PROCEED)
7. Run test suite + coverage
8. 60-second codebase walkthrough
9. Rule Versioning Engine demo (Bonus Challenge)

---

## Part 1: Startup & Docker (Target: 1.5 minutes)

**Prep:** Ensure Docker is running. Delete any old physicsiq volumes `docker-compose down -v`. Open terminal in the project root.

**Action:** 
1. Type `cp .env.example .env` (or copy it manually if on Windows).
2. Type `docker-compose up --build` and hit Enter.

**Caption:** 
"PhysicsIQ API Engine Demo"
"Spinning up FastAPI & PostgreSQL via Docker Compose."
"Alembic migrations run automatically on startup to initialize the database."
"Uvicorn server is now running on port 8000."

---

## Part 2: CRUD - Create (POST) & Edge Cases (Target: 2 minutes)

**Prep:** Open Postman or a new terminal window. Have the JSON payloads ready to copy/paste.

**Action:** 
Step 1 - Execute `POST /rules` requests for UPS and CHILLER assets. 

*Rule 1 (UPS Load):*
```json
{
  "rule_id": "phys-ups-load-001",
  "asset_type": "UPS",
  "parameter": "load_pct",
  "operator": "LT",
  "threshold": 80,
  "severity": "critical",
  "standard": "IEC 62040",
  "section": "5.3"
}
```

*Rule 2 (UPS Temp):*
```json
{
  "rule_id": "phys-ups-temp-001",
  "asset_type": "UPS",
  "parameter": "battery_temp",
  "operator": "LT",
  "threshold": 35,
  "severity": "critical",
  "standard": "IEC 62040",
  "section": "4.1"
}
```

*Rule 3 (UPS Runtime):*
```json
{
  "rule_id": "phys-ups-runtime-001",
  "asset_type": "UPS",
  "parameter": "runtime_min",
  "operator": "GTE",
  "threshold": 15,
  "severity": "warning",
  "standard": "IEC 62040",
  "section": "6.2"
}
```

*Rule 4 (Chiller Leaving Water Temp):*
```json
{
  "rule_id": "phys-chiller-tout-001",
  "asset_type": "CHILLER",
  "parameter": "leaving_water_temp",
  "operator": "LTE",
  "threshold": 7,
  "severity": "critical",
  "standard": "ASHRAE 90.4",
  "section": "6.1"
}
```

*Rule 5 (Chiller COP):*
```json
{
  "rule_id": "phys-chiller-cop-001",
  "asset_type": "CHILLER",
  "parameter": "cop",
  "operator": "GTE",
  "threshold": 5.0,
  "severity": "warning",
  "standard": "ISO 50001",
  "section": "4.4"
}
```

Step 2 - Duplicate Rule (409 Conflict):
Attempt to `POST` the exact same `phys-ups-load-001` payload from Step 1 again.
*Observe the 409 Conflict response.*

**Caption:** 
"Populating the deterministic rules engine."
"Creating a CRITICAL rule: UPS Load < 80% (IEC 62040)."
"Creating a CRITICAL rule: UPS Temp < 35°C (IEC 62040)."
"Creating a WARNING rule: UPS Runtime >= 15 min (IEC 62040)."
"Creating CRITICAL rule: Chiller Leaving Water Temp <= 7°C (ASHRAE 90.4)."
"Creating WARNING rule: Chiller COP >= 5.0 (ISO 50001)."
"Rules created successfully with HTTP 201."
"Handling Create Edge Cases:"
"Attempting to recreate an existing rule..."
"API rejects it with HTTP 409 Conflict (Duplicate Rule)."

---

## Part 3: CRUD - Read (GET) & Edge Cases (Target: 1 minute)

**Action:** 
Step 1 - List all rules: 
Hit `GET http://localhost:8000/rules`

Step 2 - Filter rules: 
Hit `GET http://localhost:8000/rules?asset_type=UPS`
Hit `GET http://localhost:8000/rules?asset_type=CHILLER`

Step 3 - Not Found (404):
Hit `GET http://localhost:8000/rules/non-existent-rule-999`
*Observe the 404 Not Found response.*

**Caption:** 
"GET /rules returns all active physics rules."
"Filtering by asset_type=UPS."
"Filtering by asset_type=CHILLER."
"Composite database indexes ensure fast lookups."
"Handling Read Edge Cases:"
"Fetching a non-existent rule safely returns HTTP 404 Not Found."

---

## Part 4: CRUD - Update (PUT) & Delete (DELETE) & Edge Cases (Target: 1.5 minutes)

**Action:**

Step 1 - Update a Rule:
Hit `PUT http://localhost:8000/rules/phys-ups-load-001`
```json
{
  "threshold": 75
}
```
*Observe the 200 OK response.*

Step 2 - Delete a Rule:
Hit `DELETE http://localhost:8000/rules/phys-chiller-cop-001`
*Observe the 204 No Content response.*

Step 3 - Verify Deletion:
Hit `GET http://localhost:8000/rules/phys-chiller-cop-001`
*Observe the 404 Not Found response.*

Step 4 - Delete Non-Existent (404 Not Found):
Hit `DELETE http://localhost:8000/rules/non-existent-rule-999`
*Observe the 404 Not Found response.*

**Caption:** 
"Updating a rule via PUT /rules/{id}..."
"HTTP 200 OK returned."
"Deleting a rule via DELETE /rules/{id}..."
"HTTP 204 No Content returned."
"Rule is safely soft-deleted (archived)."
"Subsequent GET requests correctly return 404 Not Found."
"Handling Delete Edge Cases:"
"Attempting to delete a non-existent rule safely returns 404 Not Found."

---

## Part 5: Validation - BLOCKED (Target: 1 minute)

**Action:** 
Hit `POST http://localhost:8000/validate` with a violating payload:
```json
{
  "asset_type": "UPS",
  "asset_id": "ups-dc-rack-04",
  "telemetry": {
    "load_pct": 85,
    "battery_temp": 26,
    "runtime_min": 20
  }
}
```

**Caption:** 
"Validating telemetry for a UPS asset."
"Load is 85% — violating the updated 75% threshold."
"API returns a BLOCKED decision."
"Score is deducted. Evidence array provides a clear explanation."
"Critical violations immediately escalate to BLOCKED to halt operations."

---

## Part 6: Validation - SAFE_TO_PROCEED (Target: 1 minute)

**Action:** 
Hit `POST http://localhost:8000/validate` with a healthy payload:
```json
{
  "asset_type": "UPS",
  "asset_id": "ups-dc-rack-04",
  "telemetry": {
    "load_pct": 50,
    "battery_temp": 26,
    "runtime_min": 20
  }
}
```

**Caption:** 
"Adjusting telemetry: load is now a safe 50%."
"Engine deterministically recalculates."
"Perfect score of 100 -> SAFE_TO_PROCEED."
"All evidence records show PASSED."

---

## Part 7: Testing & Coverage (Target: 1.5 minutes)

**Prep:** Open a terminal in the project root, ensure you are in the python virtual environment where dependencies are installed. (Stop docker-compose if necessary, ensure local DB is configured in .env).

**Action:** 
Run `pytest tests/ --cov=src --cov-report=term-missing -v`

**Caption:** 
"Running the robust Pytest suite."
"Testing idempotency, all 6 operators, and decision states."
"All tests pass successfully."
">85% line coverage achieved across the core business logic."

---

## Part 8: Codebase Walkthrough (Target: 1 - 1.5 minutes)

**Prep:** Open your IDE (e.g., VS Code). Open `src/services/validation_service.py` and `src/validators/rule_evaluator.py`.

**Action:** 
Scroll through the file tree and briefly show the validation service.

**Caption:** 
"Architectural Walkthrough: Strict Layered Design."
"API Layer handles HTTP. Service Layer orchestrates."
"Deterministic Core (validators, evidence, scorecard) has no side-effects."
"evaluated_at timestamp is generated at the API boundary and passed down."
"Zero database/network calls inside the validation engine = pure determinism."

---

## Part 9: Rule Versioning Engine - Bonus Challenge (Target: 2 minutes)

**Prep:** Switch back to Postman or terminal. The `phys-ups-load-001` rule should have been updated in Part 4.

**Action:**

Step 1 - Show the current version of the load rule:
Hit `GET http://localhost:8000/rules/phys-ups-load-001/versions/current`

Step 2 - Update the severity from critical to warning:
```json
PUT http://localhost:8000/rules/phys-ups-load-001
{
  "severity": "warning"
}
```

Step 3 - Retrieve full version history:
Hit `GET http://localhost:8000/rules/phys-ups-load-001/versions`

Step 4 - Retrieve a specific archived version:
Hit `GET http://localhost:8000/rules/phys-ups-load-001/versions/1`

**Caption:** 
"Bonus Challenge: Rule Versioning Engine."
"Production standards change. We must track every edit immutably."
"In Part 4, we updated our threshold from 80 to 75..."
"Instead of overwriting the row, V1 was archived and a new V2 was created automatically."
"Updating severity to 'warning'..."
"V2 is archived. New V3 is created."
"GET /versions returns the complete history: V3, V2, V1."
"We can retrieve any historical snapshot to reconstruct past audits."
"Immutable ledger guarantees 100% compliance with industrial audit standards."
