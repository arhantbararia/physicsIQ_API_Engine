# PhysicsIQ API Engine: Instructions, Rules & Constraints

This document consolidates all critical constraints, architectural guidelines, and automatic disqualifiers from the assignment specification. It serves as the primary reference guide for the remaining development phases.

## 1. Automatic Disqualifiers (Must Not Fail)
- **Zero Manual Steps for Startup:** The system **MUST** start end-to-end with a single `docker-compose up` command from a clean clone.
- **Strict `POST /validate` Schema:** The validation endpoint **MUST** return a structurally valid response containing `decision`, `overall_score`, and `evidence` fields.
- **Evidence Record Integrity:** Every evidence record **MUST** contain `rule_id`, `verdict` (`PASSED`, `VIOLATED`, `UNKNOWN`), and `explanation`.
- **Zero Hardcoded Secrets:** No database credentials or secrets may be hardcoded anywhere in the source code; they must be provided strictly via environment variables.
- **Original Test Suites:** Never copy test suites. All tests must be written from scratch, even if they appear boilerplate.

## 2. Architectural Boundaries & Layering
Strict separation of concerns is a graded criterion:
- `src/api/*.py`: **HTTP routing only.** No SQL, no business logic, no math.
- `src/services/*.py`: **Orchestration and database interaction.** No HTTP concerns (except raising HTTPExceptions if necessary), no raw operator math.
- `src/validators/rule_evaluator.py`: **Pure operator comparison.** No database access, no API models. Supports deterministic evaluation of `LT`, `GT`, `LTE`, `GTE`, `EQ`, and `BETWEEN`.
- `src/scorecard/scorecard_engine.py`: **Score math and decision state logic only.**
- `src/evidence/evidence_engine.py`: **Evidence record construction only.** No scoring math.

## 3. PhysicsIQ Engine Rules (Phases 2 & 3)
- **Deterministic Validation:** The validation engine must be entirely deterministic. Given the same telemetry and the same active rules, the system must always produce the exact same output. No probability, no language models.
- **Supported Operators:** The `rule_evaluator` must correctly handle the six operator types. For `BETWEEN`, a value strictly inside the range is `PASSED`, and outside is `VIOLATED`.
- **Decision States:** The scorecard engine must resolve to one of four states:
    1. `SAFE_TO_PROCEED`
    2. `PROCEED_WITH_CAUTION`
    3. `IMT_REVIEW_REQUIRED`
    4. `BLOCKED`
- **Missing Data (UNKNOWN Verdict):** If a rule requires a parameter that is missing from the incoming telemetry, the verdict is `UNKNOWN`, and the explanation must follow the specific template required for missing data.
- **Performance:** `POST /validate` must return a decision in < 200ms at the 99th percentile.

## 4. Non-Functional Requirements (NFRs)
- **Database Pooling:** SQLAlchemy must maintain a connection pool (e.g., `pool_size >= 5`). *(Implemented in Phase 1)*
- **Transactional Safety:** Rule creation and modification must use transactions (`db.commit()`, `db.rollback()`) to prevent orphaned records or partial failures. *(Implemented in Phase 1)*
- **Configuration Management:** All magic numbers (e.g., score deductions, thresholds) must be extractable to a configuration file or environment variables. Do not hardcode logic deductions.
- **Documentation Standards:** Every public function, class, and method must contain clear and descriptive docstrings.
- **Structured Logging:** The application must emit structured JSON/dictionary logs for specific events (Rule created, Rule updated, Rule deleted, Validation triggered, Validation complete, Rule violated, Database error). *(Implemented in Phase 1)*
- **Input Validation:** Input validation must occur entirely at the Pydantic model boundary before any service or database interaction.
- **Idempotency:** Validation is idempotent. Rule modifications should not silently corrupt historical audit logs (handled by generating a new `validation_audit` record for every request).

## 5. Testing Discipline
- **Coverage Minimums:** 
    - $\ge$ 85% coverage across all modules.
    - $\ge$ 95% coverage for critical engine modules (`rule_evaluator.py`, `scorecard_engine.py`, `evidence_engine.py`).
- **Test Environments:** The test suite must be runnable both inside a Docker container and locally against a standalone PostgreSQL instance.
- **Transaction Rollbacks:** Tests must clean up after themselves, ideally providing transactional rollback per test to isolate state.

## 6. Dockerization & Deployment (Phase 4)
- Must include a `Dockerfile` for the FastAPI service and a `docker-compose.yml` that provisions both the database and the API.
- The service must automatically run Alembic migrations on startup so the database schema is immediately ready for use.
- A `README.md` and architecture documentation must be provided, explaining design decisions and API contracts comprehensively.

## 7. Final Deliverables (Phase 5)
- **Demo Video (5-10 minutes):** Must demonstrate a `POST /validate` request resulting in a `BLOCKED` decision, and another resulting in a `SAFE_TO_PROCEED` decision.
- **Code Linters:** Must pass all configured linters (e.g., `ruff`).
- **Submission Check:** Ensure all required API endpoints are accessible, error handling gracefully masks internal tracebacks, and all `validation_audit` fields populate correctly.
