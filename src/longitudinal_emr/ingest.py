"""Ingestion: load EMR tables from CSV/Parquet and standardize into events_long.

Supports a configuration-driven mapping layer (YAML) so source column names
and filenames can vary by hospital or extract without touching package code.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import pandas as pd
import yaml


def _read_table(path: Path) -> pd.DataFrame:
    if path.suffix.lower() == ".parquet":
        return pd.read_parquet(path)
    return pd.read_csv(path)


@dataclass
class EMRDataset:
    """Holds raw EMR tables and converts them to the canonical events_long format."""

    patients: pd.DataFrame
    encounters: pd.DataFrame
    diagnoses: pd.DataFrame
    labs: pd.DataFrame
    medications: pd.DataFrame
    mapping: dict = field(default_factory=dict)

    @classmethod
    def from_parquet(cls, patients, encounters, diagnoses, labs, medications):
        return cls(
            patients=_read_table(Path(patients)),
            encounters=_read_table(Path(encounters)),
            diagnoses=_read_table(Path(diagnoses)),
            labs=_read_table(Path(labs)),
            medications=_read_table(Path(medications)),
        )

    @classmethod
    def from_csv(cls, patients, encounters, diagnoses, labs, medications):
        return cls(
            patients=pd.read_csv(patients),
            encounters=pd.read_csv(encounters),
            diagnoses=pd.read_csv(diagnoses),
            labs=pd.read_csv(labs),
            medications=pd.read_csv(medications),
        )

    def to_events(self) -> pd.DataFrame:
        """Convert all source tables into the canonical long-format events table."""
        frames = []

        enc = self.encounters.copy()
        if not enc.empty:
            frames.append(pd.DataFrame({
                "patient_id": enc["patient_id"].astype(str),
                "event_id": [str(uuid.uuid4()) for _ in range(len(enc))],
                "event_time": pd.to_datetime(enc["admission_time"]),
                "event_end_time": pd.to_datetime(enc.get("discharge_time")),
                "event_type": "encounter",
                "concept_code": None,
                "concept_name": enc.get("encounter_type"),
                "value_num": None,
                "unit": None,
                "value_text": None,
                "status": None,
                "encounter_id": enc["encounter_id"].astype(str),
                "source_system": "emr",
                "source_table": "encounters",
                "source_row_id": enc["encounter_id"].astype(str),
            }))

        dx = self.diagnoses.copy()
        if not dx.empty:
            frames.append(pd.DataFrame({
                "patient_id": dx["patient_id"].astype(str),
                "event_id": [str(uuid.uuid4()) for _ in range(len(dx))],
                "event_time": pd.to_datetime(dx["diagnosis_time"]),
                "event_end_time": None,
                "event_type": "diagnosis",
                "concept_code": dx.get("code"),
                "concept_name": dx.get("diagnosis_name"),
                "value_num": None,
                "unit": None,
                "value_text": None,
                "status": None,
                "encounter_id": dx.get("encounter_id", pd.Series(dtype=str)).astype(str),
                "source_system": "emr",
                "source_table": "diagnoses",
                "source_row_id": dx.index.astype(str),
            }))

        labs = self.labs.copy()
        if not labs.empty:
            frames.append(pd.DataFrame({
                "patient_id": labs["patient_id"].astype(str),
                "event_id": [str(uuid.uuid4()) for _ in range(len(labs))],
                "event_time": pd.to_datetime(labs["result_time"]),
                "event_end_time": None,
                "event_type": "lab",
                "concept_code": labs.get("test_code"),
                "concept_name": labs.get("test_name"),
                "value_num": labs.get("value_num"),
                "unit": labs.get("unit"),
                "value_text": None,
                "status": None,
                "encounter_id": labs.get("encounter_id", pd.Series(dtype=str)).astype(str),
                "source_system": "emr",
                "source_table": "labs",
                "source_row_id": labs.index.astype(str),
            }))

        meds = self.medications.copy()
        if not meds.empty:
            frames.append(pd.DataFrame({
                "patient_id": meds["patient_id"].astype(str),
                "event_id": [str(uuid.uuid4()) for _ in range(len(meds))],
                "event_time": pd.to_datetime(meds["medication_time"]),
                "event_end_time": None,
                "event_type": "medication",
                "concept_code": meds.get("medication_code"),
                "concept_name": meds.get("medication_name"),
                "value_num": None,
                "unit": None,
                "value_text": meds.get("action"),
                "status": None,
                "encounter_id": meds.get("encounter_id", pd.Series(dtype=str)).astype(str),
                "source_system": "emr",
                "source_table": "medications",
                "source_row_id": meds.index.astype(str),
            }))

        if not frames:
            return pd.DataFrame()

        events = pd.concat(frames, ignore_index=True)
        events = events.sort_values(["patient_id", "event_time"]).reset_index(drop=True)
        return events


def _load_mapping(mapping_path: str) -> dict:
    with open(mapping_path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _apply_column_mapping(df: pd.DataFrame, column_map: Optional[dict]) -> pd.DataFrame:
    if not column_map:
        return df
    inverse = {source: canonical for canonical, source in column_map.items()}
    return df.rename(columns=inverse)


def dataset_from_mapping(mapping_path: str, data_dir: str) -> EMRDataset:
    """Build an EMRDataset using a YAML mapping configuration.

    See examples/mapping.yml for the expected structure: per table, a source
    filename and a mapping from canonical column names to source columns.
    """
    mapping = _load_mapping(mapping_path)
    base = Path(data_dir)

    tables = {}
    for table_name in ["patients", "encounters", "diagnoses", "labs", "medications"]:
        table_cfg = mapping.get(table_name, {})
        filename = table_cfg.get("file", f"{table_name}.csv")
        columns = table_cfg.get("columns", {})
        path = base / filename
        if path.exists():
            raw = _read_table(path)
            tables[table_name] = _apply_column_mapping(raw, columns)
        else:
            tables[table_name] = pd.DataFrame()

    return EMRDataset(
        patients=tables["patients"],
        encounters=tables["encounters"],
        diagnoses=tables["diagnoses"],
        labs=tables["labs"],
        medications=tables["medications"],
        mapping=mapping,
    )
