from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field


class MshMetadata(BaseModel):
    """Envelope fields derived from MSH (message header)."""

    message_datetime: Optional[str] = Field(
        default=None,
        description="MSH-7 — date/time of message (HL7 TS string as sent).",
    )
    sending_application: Optional[str] = Field(default=None, description="MSH-3 — sending application.")
    sending_facility: Optional[str] = Field(default=None, description="MSH-4 — sending facility.")
    receiving_application: Optional[str] = Field(default=None, description="MSH-5 — receiving application.")
    receiving_facility: Optional[str] = Field(default=None, description="MSH-6 — receiving facility.")
    message_type: str = Field(description="MSH-9.1 — message code (e.g. ADT).")
    trigger_event: str = Field(description="MSH-9.2 — trigger event (e.g. A01, A04, A08).")
    message_structure: Optional[str] = Field(
        default=None,
        description="MSH-9.3 — message structure if present.",
    )
    message_control_id: str = Field(description="MSH-10 — unique control id for idempotency.")
    hl7_version: str = Field(description="MSH-12 — HL7 version ID.")


class PatientCanonical(BaseModel):
    """Patient slice from PID — enough for portal + downstream mapping."""

    primary_id: str = Field(description="Primary patient id (first repetition of PID-3 CX).")
    assigning_authority: Optional[str] = Field(
        default=None,
        description="Authority for primary id when present in CX.",
    )
    identifier_type_code: Optional[str] = Field(
        default=None,
        description="Identifier type code when present (PID-3).",
    )
    family_name: Optional[str] = Field(default=None, description="PID-5.1 family name.")
    given_name: Optional[str] = Field(default=None, description="PID-5.2 given name.")
    birth_date: Optional[str] = Field(default=None, description="PID-7 birth date (HL7 DT).")
    administrative_sex: Optional[str] = Field(default=None, description="PID-8 administrative sex.")


class EncounterCanonical(BaseModel):
    """Visit / encounter slice from PV1 for ADT context."""

    visit_number: Optional[str] = Field(
        default=None,
        description="PV1 visit number — first non-empty of PV1-19 / PV1-20 (site-dependent)."
    )
    patient_class: Optional[str] = Field(default=None, description="PV1-2 patient class.")
    assigned_location: Optional[str] = Field(default=None, description="PV1-3 assigned patient location.")
    attending_physician: Optional[str] = Field(
        default=None,
        description="PV1-7 attending physician (XCN string as sent).",
    )
    admit_datetime: Optional[str] = Field(
        default=None,
        description="PV1-44 admit date/time when present (HL7 TS).",
    )
    discharge_datetime: Optional[str] = Field(
        default=None,
        description="PV1-45 discharge date/time when present (HL7 TS).",
    )
    event_recorded_datetime: Optional[str] = Field(
        default=None,
        description="EVN-2 recorded date/time when EVN segment is present.",
    )


class AdtCanonicalMessage(BaseModel):
    """One normalized ADT message ready for persistence or FHIR projection."""

    metadata: MshMetadata
    patient: PatientCanonical
    encounter: EncounterCanonical
    raw_payload_sha256: Optional[str] = Field(
        default=None,
        description="SHA-256 hex of raw message bytes for lineage (set at ingest).",
    )
