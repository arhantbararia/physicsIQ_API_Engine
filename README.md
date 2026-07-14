# PhysicsIQ API Engine

PhysicsIQ™ is a critical validation engine designed for industrial infrastructure (data centers, manufacturing). It acts as a deterministic, stateless firewall that evaluates incoming telemetry against a corpus of engineering rules (e.g., thermal, electrical, and mechanical tolerances). By enforcing strict thresholds derived from real-world engineering standards (like IEC 62040 and ASHRAE 90.4), PhysicsIQ™ guarantees that mission-critical assets remain within safe operational bounds, returning comprehensive evidence and a scorecard decision (SAFE_TO_PROCEED, BLOCKED, etc.) for every validation request.

---

## Architecture

PhysicsIQ utilizes a purely deterministic core wrapped inside an API and Service layer, guaranteeing side-effect-free testability and robust auditability.

```text
┌──────────────────────────────────────────────────────────────────┐
│                    PHYSICSIQ SERVICE BOUNDARY                   │
│                                                                  │
│  ┌─────────────────────────────────────────────────────────┐     │
│  │                     API LAYER (FastAPI)                 │     │
│  │   POST /rules   GET /rules   PUT /rules   POST /validate│     │
│  └────────────────────────┬────────────────────────────────┘     │
│                           │                                      │
│  ┌────────────────────────▼────────────────────────────────┐     │
│  │                   SERVICE LAYER                         │     │
│  │         RuleService             ValidationService       │     │
│  └──────────┬───────────────────────────┬──────────────────┘     │
│             │                           │                        │
│  ┌──────────▼──────────┐   ┌───────────▼───────────────────┐     │
│  │   DATABASE LAYER    │   │      VALIDATION LAYER         │     │
│  │  SQLAlchemy ORM     │   │   RuleEvaluator               │     │
│  │  Alembic Migrations │   │   (Operator Logic)            │     │
│  │  PostgreSQL         │   └──────────┬────────────────────┘     │
│  └─────────────────────┘              │                          │
│                                       │                          │
│               ┌───────────────────────┼──────────────────┐       │
│               │                       │                  │       │
│  ┌────────────▼────────┐ ┌────────────▼──────┐  ┌───────▼────┐   │
│  │  EVIDENCE ENGINE    │ │  SCORECARD ENGINE │  │ AUDIT LOG  │   │
│  │  EvidenceEngine     │ │  ScorecardEngine  │  │ (database) │   │
│  │  (Record Builder)   │ │  (Score + Decision)  └────────────┘   │
│  └─────────────────────┘ └────────────────────┘                  │
│                                                                  │
└──────────────────────────────────────────────────────────────────┘
                        │
               ┌────────▼────────┐
               │   PostgreSQL    │
               │  rules table    │
               │  audit table    │
               └─────────────────┘
```
*A detailed walkthrough is available in [docs/architecture.md](docs/architecture.md).*

---

## Technology Stack

| Component | Technology | Version |
| :--- | :--- | :--- |
| **Language** | Python | 3.12-slim |
| **Web Framework** | FastAPI | 0.110.0+ |
| **Server** | Uvicorn | 0.29.0+ |
| **Database** | PostgreSQL | 15-alpine |
| **ORM** | SQLAlchemy | 2.0+ |
| **Migrations** | Alembic | 1.13.0+ |
| **Data Validation** | Pydantic | 2.6.0+ |
| **Testing** | Pytest, Pytest-cov | 8.1.0+, 5.0.0+ |

---

## Setup Instructions

### Option A: Docker Compose (Recommended)

To run the full stack via Docker, execute:

```bash
# 1. Clone the repository
git clone <your-repo-url>
cd physicsiq

# 2. Setup the environment file
cp .env.example .env

# 3. Build and launch the containers
docker-compose up --build
```
> The API will be available at `http://localhost:8000` and Swagger UI at `http://localhost:8000/docs`. Alembic migrations will run automatically on startup.

### Option B: Local Development (Virtual Environment)

To run locally for development or testing:

```bash
# 1. Start a local Postgres database
docker run --name physicsiq-dev-db -e POSTGRES_PASSWORD=password -e POSTGRES_USER=test -e POSTGRES_DB=physicsIQ_db -p 5432:5432 -d postgres:15-alpine

# 2. Create a virtual environment
python -m venv env
source env/bin/activate  # (On Windows: .\env\Scripts\activate)

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure .env with your local DB credentials
echo 'DATABASE_URL="postgresql://test:password@localhost:5432/physicsIQ_db?sslmode=disable"' > .env

# 5. Run database migrations
alembic upgrade head

# 6. Start the development server
uvicorn src.main:app --reload
```

---

## API Documentation

Below are `curl` examples for the core endpoints. Also explore the interactive Swagger UI at `http://localhost:8000/docs`.

### 1. Create a Rule (`POST /rules`)
```bash
curl -X POST http://localhost:8000/rules \
  -H "Content-Type: application/json" \
  -d '{
    "rule_id": "phys-ups-load-001",
    "asset_type": "UPS",
    "parameter": "load_pct",
    "operator": "LT",
    "threshold": 80,
    "unit": "%",
    "severity": "critical"
  }'
```

### 2. List Rules (`GET /rules`)
```bash
# Fetch all active rules
curl -X GET http://localhost:8000/rules

# Filter by asset_type
curl -X GET "http://localhost:8000/rules?asset_type=UPS"
```

### 3. Get Rule by ID (`GET /rules/{id}`)
```bash
curl -X GET http://localhost:8000/rules/phys-ups-load-001
```

### 4. Update Rule (`PUT /rules/{id}`)
```bash
curl -X PUT http://localhost:8000/rules/phys-ups-load-001 \
  -H "Content-Type: application/json" \
  -d '{
    "threshold": 75,
    "severity": "warning"
  }'
```

### 5. Delete Rule (`DELETE /rules/{id}`)
```bash
# Performs a soft-delete (sets active=false)
curl -X DELETE http://localhost:8000/rules/phys-ups-load-001 -I
# Returns HTTP 204 No Content
```

### 6. Validate Telemetry (`POST /validate`)
```bash
curl -X POST http://localhost:8000/validate \
  -H "Content-Type: application/json" \
  -d '{
    "asset_type": "UPS",
    "asset_id": "ups-dc-rack-04",
    "telemetry": {
      "load_pct": 85,
      "battery_temp": 26,
      "runtime_min": 20
    }
  }'
```

---

## Database Design

PhysicsIQ uses two primary tables.

### 1. `rules` table
Stores the active and historical physics rules.
- **id** (PK): Internal auto-increment ID.
- **rule_id** (Unique): Human-readable string identifier (e.g., `phys-ups-load-001`).
- **asset_type**, **parameter**, **operator**, **threshold**: Core evaluation logic fields.
- **active**: Boolean flag indicating if the rule is currently active. Used for soft deletion.
- **Indexes**: Includes composite indices on `(asset_type, active)` for rapid validation lookups.

### 2. `validation_audit` table
Maintains an immutable historical ledger of every validation requested.
- **id** (PK): Auto-increment ID.
- **telemetry** (JSONB): The exact raw telemetry supplied.
- **evidence** (JSONB): The fully evaluated evidence records.
- **decision**, **overall_score**, **domain_scores**: The resulting deterministic scorecard.
- **validated_at**: The ISO-8601 timestamp establishing the temporal boundary.

---

## Testing Instructions

The repository includes a comprehensive 20+ unit and integration test suite with transaction rollback isolating DB side-effects.

To run the tests and generate a coverage report:

```bash
# Ensure you are in your active virtual environment
pytest tests/ --cov=src --cov-report=term-missing -v
```

**Coverage Report:**
The test suite ensures >85% overall coverage across all determinism boundaries, yielding a terminal output detailing line-by-line coverage gaps. For an HTML report, replace `--cov-report=term-missing` with `--cov-report=html` (which lands in the `htmlcov/` folder).

---

## Sample Rule Dataset

The project includes a seed dataset containing **12 fully-specified physics rules** located at `fixtures/sample_rules.json`. It covers **5 asset types** (UPS, CRAC, CHILLER, PDU, GENERATOR) across all **6 operators** (LT, GT, LTE, GTE, EQ, BETWEEN) reflecting real engineering safety standards. 

Here are 5 highlighted examples:

1. **`phys-ups-load-001` (UPS)**: Ensures load percentage remains strictly less than (`LT`) 80% to prevent cascading electrical overload, referencing **IEC 62040 §5.3**. (Critical).
2. **`phys-crac-humid-001` (CRAC)**: Validates that the return air humidity remains `BETWEEN` 40% and 60% to prevent static electricity discharge (low) or condensation (high) per **ASHRAE 90.4**. (Warning).
3. **`phys-chiller-tout-001` (CHILLER)**: Critical mechanical check that leaving water temperature is `LTE` 7°C, ensuring sufficient cooling capacity is supplied to the data hall loop.
4. **`phys-pdu-voltage-001` (PDU)**: Uses the `EQ` operator to verify nominal voltage delivery is precisely 230V at the distribution unit, protecting sensitive IT equipment as per **IEC 60364**.
5. **`phys-gen-freq-001` (GENERATOR)**: Uses a `BETWEEN` operator on frequency [49.5Hz, 50.5Hz] to maintain power quality within **IEC 61508 SIL2** functional safety requirements.

To load the entire sample set against a running API:
```bash
python -c "
import json, httpx
rules = json.load(open('fixtures/sample_rules.json'))
for r in rules: httpx.post('http://localhost:8000/rules', json=r)
"
```

---

## Design Decisions

1. **Soft-Delete over Hard-Delete**:
   The `DELETE /rules/{id}` endpoint modifies the `active` boolean flag instead of permanently erasing the row (`db.delete()`). This ensures the structural integrity of historical audits, meaning past validations in `validation_audit` can still trace back to the exact definitions of legacy rules without breaking referential concepts.

2. **Domain Score Derivation via Stateless Mapping**:
   Instead of forcing the client to specify a `domain` (electrical, thermal, mechanical) in every rule or telemetry payload, the domain is inherently inferred via the `DOMAIN_MAP` in `ScorecardEngine` based entirely on `asset_type` (e.g., CRAC -> thermal). This keeps the API schema clean, reduces client burden, and isolates domain modeling within the backend domain logic.

3. **Explicit Evaluated-At Boundary**:
   To strictly satisfy idempotency requirements, `datetime.now(timezone.utc)` is *only* invoked at the extreme API boundary layer (`src/api/validate.py`). It is then passed down into `validate_asset()`, `RuleEvaluator`, and `EvidenceEngine` as a pure parameter. This guarantees the core rules engine is completely devoid of systemic side-effects.

4. **Rule Versioning Engine (Bonus Challenge)**:
   The system implements an immutable ledger for physics rules. Instead of mutating rows during `PUT` and `DELETE` operations, the service layer automatically archives the current version (by setting `effective_to = NOW()`) and inserts a brand new version of the rule. This ensures that historical validation audits can always be traced back to the exact version of the rule that was active at the time, guaranteeing 100% compliance with strict industrial audit standards. Additional API endpoints (`/versions`, `/versions/current`, `/versions/{version}`) expose this history.
