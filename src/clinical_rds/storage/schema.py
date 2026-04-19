from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from sqlalchemy import DateTime, ForeignKey, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    pass


class PatientRow(Base):
    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    primary_id: Mapped[str] = mapped_column(String(255), index=True)
    assigning_authority: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    identifier_type_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    family_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    given_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    birth_date: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    administrative_sex: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    encounters: Mapped[List["EncounterRow"]] = relationship(back_populates="patient")


class EncounterRow(Base):
    __tablename__ = "encounters"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    message_control_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    trigger_event: Mapped[str] = mapped_column(String(16))
    message_type: Mapped[str] = mapped_column(String(16))
    message_datetime: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    sending_application: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    sending_facility: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    receiving_application: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    receiving_facility: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    hl7_version: Mapped[str] = mapped_column(String(16))
    visit_number: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    patient_class: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    assigned_location: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    attending_physician: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    admit_datetime: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    discharge_datetime: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    event_recorded_datetime: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    raw_payload_sha256: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    patient: Mapped["PatientRow"] = relationship(back_populates="encounters")


def create_engine_from_url(database_url: str):
    return create_engine(database_url, future=True)


def init_db(engine) -> None:
    Base.metadata.create_all(engine)
    from clinical_rds.storage.migrate import apply_runtime_migrations

    apply_runtime_migrations(engine)
