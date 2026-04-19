# ADT v2 prototype — architecture and handoff

## Decision (architect)

**Chosen pattern:** **Canonical relational store + HL7 v2 ingest pipeline** for the first slice (ADT only).

- **Why:** Supports your long-term goal (relational DB, portal on normalized data, later FHIR/CQL) while staying small: ADT maps cleanly to **patient + encounter** rows and proven tooling exists (`hl7apy`).
- **Prototype DB:** **SQLite** on disk for zero setup; schema mirrors what you would deploy on **PostgreSQL** next. Runtime **migrations** add new columns on upgrade.
- **Consumption:** **Read-only FastAPI portal** over the same DB (presentation layer). **No auth** in prototype—add before any PHI exposure.
- **Operations:** Structured **logging**, **SHA-256** fingerprint per message for lineage, **batch** and **seed** loaders.
- **ADT mapping:** Broad **ADT** triggers (validated pattern); **MSH 3–6** lineage, **EVN-2** when present, **PV1** including admit/discharge and attending; **patient** demographics merge on repeat patient key.
- **Out of scope:** FHIR/CCDA ingest, FHIR API, CQL, authenticated portal.

## Requirements passed to data modeler

- Define **Pydantic v2** canonical types for parsed ADT payloads: patient demographics, encounter/visit context, envelope metadata (MSH).
- Types must be **stable for mapping** from PID/PV1 (and optional PD1) with explicit optionals where HL7 allows absence.

## Requirements passed to pydev

- Use **hl7apy** to parse ADT messages; fail with clear errors on malformed messages.
- Map supported **ADT trigger events** (at minimum **A01, A04, A08**; store **event code** on encounter) into canonical models.
- Persist via **SQLAlchemy 2.x** to SQLite; provide a **CLI** to parse a file or stdin and load the DB.
- Keep functions **small and testable**; no mapping tables in YAML yet (that remains **mapper** for later).

## writer log

| Date       | Step                         | Notes |
|------------|------------------------------|-------|
| 2026-04-18 | Architect + prototype v0   | ADT-only pipeline: `clinical_rds.models.canonical`, `clinical_rds.hl7` (parse + map), `clinical_rds.storage`, CLI `python -m clinical_rds load`, tests in `tests/test_adt_ingest.py`. New agent: `.cursor/rules/writer.mdc`. |
| 2026-04-18 | Portal (presentation layer)   | FastAPI + Jinja2 read-only UI: `clinical_rds.portal.app`, `python -m clinical_rds portal`, tests in `tests/test_portal.py`. |
| 2026-04-18 | Professional ADT + ops         | `config.py`, `logging_config.py`, `load-batch`, `seed`, expanded ADT map + schema (lineage, discharge, fingerprint), `examples/adt_samples/*.hl7`, `tests/test_seed_samples.py`. |

## Next prompts (readable summaries)

- **Done this session:** ADT-only prototype codebase; writer rule added; this log started.
- **Suggested next:** MLLP listener; Postgres config; mapper-owned YAML for field maps; expand ADT types (A03/A11); FHIR projection layer when ready.
