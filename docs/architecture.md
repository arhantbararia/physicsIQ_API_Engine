# PhysicsIQ - Architecture Overview

This document describes how PhysicsIQ is structured, how its layers communicate, and why each piece exists. If you're a new developer or a reviewer, this should give you enough context to navigate the codebase without needing to read every file.

---

## What the system does

PhysicsIQ is a physics-based validation engine for data center infrastructure. Operators push real-time telemetry (temperatures, load percentages, runtimes, etc.) into the API, and the engine checks every reading against a set of engineering rules grounded in real standards like IEC 62040 and ASHRAE 90.4. The output is a deterministic scorecard that tells you whether it's safe to proceed, whether a human should review, or whether operations should halt immediately.

The key guarantee is **determinism**: give it the same telemetry and the same rule set, and you'll get the exact same score, evidence, and decision every time -- no randomness, no hidden state, no ML inference.

---

## System Diagram

```mermaid
graph TB
    Client["Client (curl / UI)"]

    subgraph ServiceBoundary["PhysicsIQ Service Boundary"]
        subgraph API["API Layer -- FastAPI"]
            R1["POST /rules"]
            R2["GET /rules"]
            R3["PUT /rules"]
            R4["DELETE /rules"]
            R5["POST /validate"]
            R6["GET /health"]
        end

        subgraph Services["Service Layer"]
            RS["RuleService"]
            VS["ValidationService"]
        end

        subgraph Core["Deterministic Core (pure functions, no I/O)"]
            RE["RuleEvaluator -- Operator Logic"]
            EE["EvidenceEngine -- Record Builder"]
            SE["ScorecardEngine -- Score + Decision"]
        end

        AuditLog["Audit Log Writer"]
    end

    DB[("PostgreSQL\n* rules\n* validation_audit")]

    Client --> API
    R1 & R2 & R3 & R4 --> RS
    R5 --> VS
    RS --> DB
    VS --> RE
    RE --> EE
    EE --> SE
    SE --> AuditLog
    AuditLog --> DB
    VS -.->|"reads active rules"| DB
```

---

## Layer-by-layer breakdown

### API Layer (`src/api/`)

This is the outer shell -- the only place that touches HTTP. FastAPI handles request parsing, Pydantic validation, and response serialization automatically, so the route handlers stay thin. There are two routers:

- **`rules.py`** -- The five CRUD endpoints for managing physics rules. Delegates everything to `RuleService` and doesn't contain any business logic itself.
- **`validate.py`** -- The single `POST /validate` endpoint. This is also where the `evaluated_at` timestamp is generated (using `datetime.now(timezone.utc)`) before being passed into the deterministic core. That boundary is intentional -- by capturing time here and threading it through as a parameter, we ensure the core validation pipeline has zero side effects.

All error handling is centralized in `src/main.py` via FastAPI exception handlers: Pydantic validation errors return `422`, HTTP exceptions return the appropriate status code, SQLAlchemy errors return `503`, and anything unexpected returns `500`. No traceback ever leaks to the client.

### Service Layer (`src/services/`)

This layer orchestrates the work but doesn't implement the math.

- **`RuleService`** handles the database lifecycle of rules using an immutable ledger pattern (Rule Versioning Engine). Instead of updating or deleting rows in place, it archives the current version and appends a new version row. It resolves rule lookups by `rule_id` and surfaces the historical versioning API.
- **`ValidationService`** is the pipeline orchestrator. Its `validate_asset()` function takes an asset type, a telemetry dictionary, and a list of currently active rules (filtered dynamically by `effective_to = NULL`), then runs them through the three core engines in sequence: evaluate -> build evidence -> score and decide. It's a pure function -- no database calls, no I/O, no timestamps generated internally.

### Deterministic Core

These three modules are the heart of the system. They take inputs and return outputs. No database, no logging, no clock access.

**RuleEvaluator** (`src/validators/rule_evaluator.py`)

Implements six comparison operators: `LT`, `GT`, `LTE`, `GTE`, `EQ`, and `BETWEEN`. Each one maps directly to a simple numeric comparison. The edge cases matter here: for strict operators (`LT`, `GT`), equality with the threshold means the rule is VIOLATED, not passed. For `BETWEEN`, the range is inclusive on both bounds. If a telemetry parameter is missing entirely, the evaluator isn't called at all -- the service layer marks that rule as `UNKNOWN` before it gets here.

**EvidenceEngine** (`src/evidence/evidence_engine.py`)

Takes the raw evaluation result and wraps it in a structured evidence record. Every record includes the rule ID, the observed value, the threshold, the verdict (`PASSED` / `VIOLATED` / `UNKNOWN`), and a human-readable explanation string that references the relevant engineering standard (e.g., *"load_pct (85) exceeded the maximum allowed threshold of 80 per IEC 62040 S5.3"*). These explanations exist so that a non-engineer reading an audit log can understand what happened.

**ScorecardEngine** (`src/scorecard/scorecard_engine.py`)

Computes the overall health score starting from a base of 100 and applying deductions:

| Verdict   | Severity  | Deduction |
|-----------|-----------|-----------|
| VIOLATED  | critical  | -30       |
| VIOLATED  | warning   | -10       |
| VIOLATED  | info      | -2        |
| UNKNOWN   | any       | -5        |

The score is clamped to a minimum of 0. After scoring, the engine determines the decision state using a priority-based approach -- critical violations always produce `BLOCKED` regardless of the numeric score, and unknown verdicts always trigger `IMT_REVIEW_REQUIRED` even if the score looks healthy. This prevents edge cases where a missing sensor reading could silently produce a "safe" result.

Domain scores are derived from a static mapping of asset types to domains (e.g., UPS -> electrical, CRAC -> thermal, PUMP -> mechanical), so clients don't need to know about domain classification.

---

## Data Flow: what happens during a `POST /validate`

Here's the step-by-step path a validation request takes through the system:

```mermaid
sequenceDiagram
    participant C as Client
    participant A as API Layer
    participant V as ValidationService
    participant R as RuleEvaluator
    participant E as EvidenceEngine
    participant S as ScorecardEngine
    participant DB as PostgreSQL

    C->>A: POST /validate (asset_type, telemetry)
    A->>A: Generate evaluated_at timestamp
    A->>DB: Query active rules for asset_type
    DB-->>A: Return matching rules
    A->>V: validate_asset(asset_type, telemetry, rules, evaluated_at)

    loop For each rule
        V->>V: Is parameter in telemetry?
        alt Parameter present
            V->>R: evaluate_rule(operator, observed, threshold)
            R-->>V: PASSED or VIOLATED
        else Parameter missing
            V->>V: Mark verdict as UNKNOWN
        end
        V->>E: build_evidence(rule, observed, verdict, evaluated_at)
        E-->>V: Evidence record with explanation
    end

    V->>S: compute_score(evidence_records)
    S-->>V: Overall score (0-100)
    V->>S: determine_decision(score, evidence_records)
    S-->>V: Decision state
    V->>S: compute_domain_scores(evidence_records, asset_type)
    S-->>V: Domain-level scores
    V-->>A: Complete validation result

    A->>DB: Insert into validation_audit
    A-->>C: JSON response (decision, score, evidence)
```

The important thing to notice is that everything between `validate_asset()` being called and it returning is pure computation -- no database reads, no clock calls, nothing that could introduce non-determinism. The DB query happens *before* entering the core, and the audit insert happens *after* it returns.

---

## Decision State Matrix

The decision logic uses priority ordering, not just score ranges:

| Priority | Decision State          | Trigger                                      | What it means operationally                    |
|----------|-------------------------|----------------------------------------------|------------------------------------------------|
| 1        | `BLOCKED`               | Any critical-severity rule violated           | Halt. Engineering intervention required.       |
| 2        | `IMT_REVIEW_REQUIRED`   | Any UNKNOWN verdict, or score between 31-60   | Don't proceed until an engineer reviews this.  |
| 3        | `PROCEED_WITH_CAUTION`  | Only warning/info violations, score 61-99     | Log the issue, monitor closely, but continue.  |
| 4        | `SAFE_TO_PROCEED`       | All rules passed, score is 100                | Everything looks healthy. No action needed.    |

A single critical violation will produce `BLOCKED` even if every other rule passed and the numeric score is technically above 30. A single unknown reading will produce `IMT_REVIEW_REQUIRED` even if the score is 95. These priority overrides exist because in industrial environments, false negatives are far more dangerous than false positives.

---

## Database Schema

Two tables, both managed through Alembic migrations:

**`rule_versions`** -- Stores the active and historical physics rules as an immutable ledger. Each rule row has a `rule_id` string, an integer `version`, an `asset_type`, a `parameter` to check, an `operator`, a `threshold`, and a `severity`. The `effective_from` and `effective_to` timestamps define exactly when this specific version was active. When rules are updated or deleted, the current row is archived (`effective_to` set to NOW) and a new version row is appended. Indexed on `effective_to` for fast active rule lookups, with a composite unique constraint on `(rule_id, version)`.

**`validation_audit`** -- An append-only ledger. Every call to `POST /validate` writes a row capturing the input telemetry (as JSONB), the resulting decision, score, domain scores, and the full evidence array. This table is never updated or deleted -- it's a permanent, immutable record of every validation the system has performed.

---

## Project Structure

```
src/
├── api/
│   ├── rules.py              # Rule CRUD endpoints
│   └── validate.py           # POST /validate endpoint
├── models/
│   ├── rule.py               # Pydantic schemas (RuleCreate, RuleUpdate, RuleResponse)
│   └── evidence.py           # Pydantic schemas (EvidenceRecord, ValidationResponse)
├── services/
│   ├── rule_service.py       # Rule lifecycle management
│   └── validation_service.py # Validation pipeline orchestrator
├── validators/
│   └── rule_evaluator.py     # Deterministic operator logic (6 operators)
├── evidence/
│   └── evidence_engine.py    # Evidence record builder + human-readable explanations
├── scorecard/
│   └── scorecard_engine.py   # Score computation, decision logic, domain scoring
├── database/
│   ├── models.py             # SQLAlchemy table definitions
│   ├── session.py            # DB engine and session factory
│   └── migrations/           # Alembic version files
├── config.py                 # Pydantic settings (reads from .env)
└── main.py                   # FastAPI app, router registration, error handlers
```

The directory structure mirrors the architecture layers: `api/` talks to `services/`, `services/` talks to `validators/`, `evidence/`, and `scorecard/`. Nothing in the deterministic core imports from `api/` or `database/`. Dependencies only flow downward.
