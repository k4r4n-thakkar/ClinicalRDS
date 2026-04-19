from __future__ import annotations

import logging
from typing import Optional

from clinical_rds.hl7.adt_constants import ADT_TRIGGER_EXAMPLES, is_plausible_adt_trigger
from clinical_rds.hl7.parser import looks_like_adt
from clinical_rds.models.canonical import (
    AdtCanonicalMessage,
    EncounterCanonical,
    MshMetadata,
    PatientCanonical,
)

logger = logging.getLogger(__name__)


def _er7(component) -> str:
    if component is None:
        return ""
    try:
        return component.to_er7()
    except Exception:
        return ""


def _cx_primary_id(pid_segment) -> tuple[str, Optional[str], Optional[str]]:
    """Return (id, assigning authority, identifier type) from PID-3 first repetition."""
    cx = getattr(pid_segment, "pid_3", None)
    if cx is None:
        raise ValueError("PID-3 (patient identifier) is required")
    er = _er7(cx)
    if not er.strip():
        raise ValueError("PID-3 is empty")
    parts = er.split("^")
    patient_id = parts[0] if parts else ""
    if not patient_id:
        raise ValueError("PID-3.1 (id) is empty")
    assigning = parts[3] if len(parts) > 3 else None
    id_type = parts[4] if len(parts) > 4 else None
    return patient_id, assigning or None, id_type or None


def _xpn_name(pid_segment) -> tuple[Optional[str], Optional[str]]:
    xpn = getattr(pid_segment, "pid_5", None)
    if xpn is None:
        return None, None
    er = _er7(xpn)
    if not er.strip():
        return None, None
    parts = er.split("^")
    family = parts[0] if len(parts) > 0 else None
    given = parts[1] if len(parts) > 1 else None
    return family or None, given or None


def _visit_number(pv1_segment) -> Optional[str]:
    """Visit number placement varies; try common fields."""
    for attr in ("pv1_19", "pv1_20", "pv1_50"):
        comp = getattr(pv1_segment, attr, None)
        if comp is None:
            continue
        er = _er7(comp).strip()
        if er:
            return er
    return None


def _optional_segment(message, name: str):
    try:
        return getattr(message, name)
    except Exception:
        return None


def map_adt_message(message) -> AdtCanonicalMessage:
    """Map an hl7apy Message to AdtCanonicalMessage. Raises ValueError on unsupported input."""
    if not looks_like_adt(message):
        raise ValueError("Not an ADT message (MSH-9 must start with ADT)")

    msh = message.MSH
    msh9 = _er7(getattr(msh, "msh_9", None))
    parts = msh9.split("^") if msh9 else []
    msg_type = parts[0] if len(parts) > 0 else ""
    trigger = parts[1] if len(parts) > 1 else ""
    structure = parts[2] if len(parts) > 2 else None
    if msg_type.upper() != "ADT" or not trigger:
        raise ValueError(f"Unexpected MSH-9: {msh9!r}")

    trigger_norm = trigger.strip().upper()
    if not is_plausible_adt_trigger(trigger_norm):
        raise ValueError(f"Invalid ADT trigger format: {trigger!r}")
    if trigger_norm not in ADT_TRIGGER_EXAMPLES:
        logger.warning("Uncommon or site-specific ADT trigger %s — still ingesting", trigger_norm)

    msh_meta = MshMetadata(
        message_datetime=_er7(getattr(msh, "msh_7", None)) or None,
        sending_application=_er7(getattr(msh, "msh_3", None)) or None,
        sending_facility=_er7(getattr(msh, "msh_4", None)) or None,
        receiving_application=_er7(getattr(msh, "msh_5", None)) or None,
        receiving_facility=_er7(getattr(msh, "msh_6", None)) or None,
        message_type=msg_type,
        trigger_event=trigger_norm,
        message_structure=structure,
        message_control_id=_er7(getattr(msh, "msh_10", None)).strip(),
        hl7_version=_er7(getattr(msh, "msh_12", None)).strip() or "UNKNOWN",
    )
    if not msh_meta.message_control_id:
        raise ValueError("MSH-10 (message control id) is required for idempotent ingest")

    try:
        pid = message.PID
    except Exception as exc:
        raise ValueError("PID segment is required for ADT") from exc

    pid_id, auth, id_type = _cx_primary_id(pid)
    family, given = _xpn_name(pid)
    patient = PatientCanonical(
        primary_id=pid_id,
        assigning_authority=auth,
        identifier_type_code=id_type,
        family_name=family,
        given_name=given,
        birth_date=_er7(getattr(pid, "pid_7", None)) or None,
        administrative_sex=_er7(getattr(pid, "pid_8", None)) or None,
    )

    evn = _optional_segment(message, "EVN")
    event_recorded = None
    if evn is not None:
        event_recorded = _er7(getattr(evn, "evn_2", None)) or None

    encounter = EncounterCanonical(event_recorded_datetime=event_recorded)
    pv1 = _optional_segment(message, "PV1")

    if pv1 is not None:
        encounter = EncounterCanonical(
            visit_number=_visit_number(pv1),
            patient_class=_er7(getattr(pv1, "pv1_2", None)) or None,
            assigned_location=_er7(getattr(pv1, "pv1_3", None)) or None,
            attending_physician=_er7(getattr(pv1, "pv1_7", None)) or None,
            admit_datetime=_er7(getattr(pv1, "pv1_44", None)) or None,
            discharge_datetime=_er7(getattr(pv1, "pv1_45", None)) or None,
            event_recorded_datetime=event_recorded,
        )

    return AdtCanonicalMessage(metadata=msh_meta, patient=patient, encounter=encounter)
