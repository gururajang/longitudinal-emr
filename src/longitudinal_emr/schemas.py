"""Canonical event schema for longitudinal-emr, validated with Pydantic."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, field_validator

EVENT_TYPES = {
    "encounter",
    "diagnosis",
    "lab",
    "medication",
    "procedure",
    "observation",
    "note",
}


class ClinicalEvent(BaseModel):
    """A single row in the canonical events_long table."""

    patient_id: str
    event_id: str
    event_time: datetime
    event_end_time: Optional[datetime] = None
    event_type: str
    concept_code: Optional[str] = None
    concept_name: Optional[str] = None
    value_num: Optional[float] = None
    unit: Optional[str] = None
    value_text: Optional[str] = None
    status: Optional[str] = None
    encounter_id: Optional[str] = None
    source_system: Optional[str] = None
    source_table: Optional[str] = None
    source_row_id: Optional[str] = None

    @field_validator("event_type")
    @classmethod
    def validate_event_type(cls, value: str) -> str:
        if value not in EVENT_TYPES:
            raise ValueError(
                f"event_type '{value}' not in allowed set {sorted(EVENT_TYPES)}"
            )
        return value

    @field_validator("event_end_time")
    @classmethod
    def validate_end_after_start(cls, value, info):
        start = info.data.get("event_time")
        if value is not None and start is not None and value < start:
            raise ValueError("event_end_time cannot be before event_time")
        return value


class Patient(BaseModel):
    patient_id: str
    birth_date: Optional[datetime] = None
    sex: Optional[str] = None


class Encounter(BaseModel):
    encounter_id: str
    patient_id: str
    admission_time: datetime
    discharge_time: Optional[datetime] = None
    encounter_type: Optional[str] = None

    @field_validator("discharge_time")
    @classmethod
    def discharge_after_admission(cls, value, info):
        admission = info.data.get("admission_time")
        if value is not None and admission is not None and value < admission:
            raise ValueError("discharge_time cannot be before admission_time")
        return value
