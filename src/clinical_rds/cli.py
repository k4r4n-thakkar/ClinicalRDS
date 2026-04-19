from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path
from typing import Optional, Tuple

from sqlalchemy.orm import Session

from clinical_rds.config import get_settings
from clinical_rds.hl7.adt_map import map_adt_message
from clinical_rds.hl7.parser import parse_hl7_text
from clinical_rds.logging_config import configure_logging
from clinical_rds.storage.repository import ingest_adt_message
from clinical_rds.storage.schema import create_engine_from_url, init_db
from clinical_rds.util.hashing import sha256_utf8

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_SAMPLES = REPO_ROOT / "examples" / "adt_samples"


def _read_message(args: argparse.Namespace) -> str:
    if args.stdin:
        return sys.stdin.read()
    if args.file:
        return Path(args.file).read_text(encoding="utf-8")
    raise SystemExit("Provide --file or --stdin")


def _ingest_raw(session: Session, raw: str) -> Tuple[str, Optional[str], Optional[str]]:
    message = parse_hl7_text(raw)
    payload = map_adt_message(message).model_copy(update={"raw_payload_sha256": sha256_utf8(raw)})
    status, enc_id = ingest_adt_message(session, payload)
    return status, payload.metadata.message_control_id, payload.metadata.trigger_event


def cmd_load(args: argparse.Namespace) -> int:
    raw = _read_message(args)
    engine = create_engine_from_url(args.database_url)
    init_db(engine)

    with Session(engine) as session:
        status, mid, trig = _ingest_raw(session, raw)
        if status == "duplicate_control_id":
            logger.info("Skipped duplicate MSH-10=%r", mid)
            session.rollback()
            return 0
        session.commit()
        logger.info("Ingested trigger=%s MSH-10=%r", trig, mid)
    return 0


def cmd_load_batch(args: argparse.Namespace) -> int:
    root = Path(args.directory)
    if not root.is_dir():
        raise SystemExit(f"Not a directory: {root}")
    files = sorted(root.glob(args.glob))
    if not files:
        logger.warning("No files matched %s under %s", args.glob, root)
        return 0

    engine = create_engine_from_url(args.database_url)
    init_db(engine)

    ok, skipped, errors = 0, 0, 0
    with Session(engine) as session:
        for path in files:
            raw = path.read_text(encoding="utf-8")
            try:
                status, mid, trig = _ingest_raw(session, raw)
                if status == "duplicate_control_id":
                    skipped += 1
                    logger.info("%s: skip duplicate %r", path.name, mid)
                    session.rollback()
                else:
                    ok += 1
                    session.commit()
                    logger.info("%s: ingested %s %r", path.name, trig, mid)
            except Exception:
                errors += 1
                session.rollback()
                logger.exception("Failed: %s", path)

    logger.info("Batch complete: inserted=%s skipped=%s errors=%s", ok, skipped, errors)
    return 0 if errors == 0 else 1


def cmd_seed(args: argparse.Namespace) -> int:
    args.directory = str(Path(args.samples))
    args.glob = "*.hl7"
    return cmd_load_batch(args)


def cmd_portal(args: argparse.Namespace) -> int:
    import uvicorn

    from clinical_rds.portal.app import create_app

    app = create_app(args.database_url)
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="clinical_rds",
        description="Clinical RDS — HL7 ADT ingest and presentation portal",
    )
    p.add_argument(
        "--log-level",
        default="INFO",
        help="Logging level (default: INFO)",
    )
    sub = p.add_subparsers(dest="command", required=True)

    load = sub.add_parser("load", help="Parse one ADT message and load into the database")
    load.add_argument(
        "--db",
        dest="database_url",
        default=None,
        help="SQLAlchemy URL (default: env CLINICAL_RDS_DATABASE_URL or sqlite file)",
    )
    src = load.add_mutually_exclusive_group(required=True)
    src.add_argument("--file", "-f", help="Path to an HL7 text file")
    src.add_argument("--stdin", action="store_true", help="Read HL7 message from stdin")
    load.set_defaults(func=cmd_load)

    batch = sub.add_parser("load-batch", help="Load every *.hl7 file from a directory")
    batch.add_argument("--db", dest="database_url", default=None)
    batch.add_argument(
        "--directory",
        "-d",
        required=True,
        help="Folder containing HL7 messages",
    )
    batch.add_argument("--glob", default="*.hl7", help="Glob under directory (default: *.hl7)")
    batch.set_defaults(func=cmd_load_batch)

    seed = sub.add_parser(
        "seed",
        help=f"Load bundled sample ADT messages from examples/adt_samples (default: {DEFAULT_SAMPLES})",
    )
    seed.add_argument("--db", dest="database_url", default=None)
    seed.add_argument(
        "--samples",
        default=str(DEFAULT_SAMPLES),
        help="Override path to sample .hl7 files",
    )
    seed.set_defaults(func=cmd_seed)

    portal = sub.add_parser("portal", help="Run read-only web UI over the database")
    portal.add_argument("--db", dest="database_url", default=None)
    portal.add_argument("--host", default="127.0.0.1", help="Bind address")
    portal.add_argument("--port", type=int, default=8765, help="Port (default: 8765)")
    portal.set_defaults(func=cmd_portal)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    configure_logging(args.log_level)

    settings = get_settings()
    for attr in ("database_url",):
        if getattr(args, attr, None) is None:
            setattr(args, attr, getattr(settings, attr))

    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
