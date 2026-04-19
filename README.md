# ClinicalRDS

Clinical data transformation stack (prototype). **HL7 v2 ADT** → canonical models → **relational store** (SQLite locally; PostgreSQL-ready). **Read-only portal** for normalized presentation.

## Quick start

```bash
cd /path/to/ClinicalRDS
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q

# Load bundled sample ADT messages (examples/adt_samples)
python -m clinical_rds seed --db sqlite:///./clinical_rds.sqlite

# Or load one message
printf '%s' 'MSH|^~\\&|...' | python -m clinical_rds load --stdin --db sqlite:///./clinical_rds.sqlite

# Or load every *.hl7 in a folder
python -m clinical_rds load-batch -d /path/to/messages --db sqlite:///./clinical_rds.sqlite

# Read-only portal
python -m clinical_rds portal --db sqlite:///./clinical_rds.sqlite
# http://127.0.0.1:8765
```

**Configuration:** optional `.env` or env vars `CLINICAL_RDS_DATABASE_URL` / `DATABASE_URL`, `CLINICAL_RDS_LOG_LEVEL`. Global CLI flags (e.g. `--log-level`) go **before** the subcommand: `python -m clinical_rds --log-level DEBUG seed`.

See `docs/prototype-adt-v2.md` for architecture and the writer log.
