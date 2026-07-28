"""Synthetic EMR data generator for safe local development and testing.

Generates a small diabetes/COPD-style patient cohort with patients,
encounters, diagnoses, labs, and medications tables.
"""

from __future__ import annotations

import random
import uuid
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

_CONDITIONS = ["Type 2 diabetes", "COPD", "Hypertension"]
_LAB_TESTS = [
    ("HbA1c", "%", 5.5, 10.5),
    ("eGFR", "mL/min/1.73m2", 45, 100),
    ("LDL-C", "mmol/L", 1.5, 4.5),
]
_MEDICATIONS = ["Metformin", "Insulin glargine", "Salbutamol", "Amlodipine"]
_ENCOUNTER_TYPES = ["Primary care", "Outpatient", "Emergency", "Inpatient"]


def generate_synthetic_emr(n_patients: int = 25, seed: int = 42) -> dict:
    """Return a dict of DataFrames: patients, encounters, diagnoses, labs, medications."""
    rng = random.Random(seed)
    patients, encounters, diagnoses, labs, medications = [], [], [], [], []

    start_date = datetime(2022, 1, 1)

    for i in range(n_patients):
        patient_id = f"P{i+1:04d}"
        birth_date = start_date - timedelta(days=rng.randint(365 * 40, 365 * 85))
        sex = rng.choice(["F", "M"])
        patients.append({"patient_id": patient_id, "birth_date": birth_date, "sex": sex})

        n_encounters = rng.randint(3, 12)
        current_date = start_date + timedelta(days=rng.randint(0, 180))

        condition = rng.choice(_CONDITIONS)
        diagnoses.append({
            "patient_id": patient_id,
            "encounter_id": None,
            "diagnosis_time": current_date,
            "code": f"ICD-{rng.randint(100, 999)}",
            "diagnosis_name": condition,
        })

        for _ in range(n_encounters):
            current_date += timedelta(days=rng.randint(10, 90))
            encounter_id = str(uuid.uuid4())
            enc_type = rng.choice(_ENCOUNTER_TYPES)
            discharge = current_date + timedelta(days=rng.randint(0, 4)) if enc_type == "Inpatient" else current_date
            encounters.append({
                "encounter_id": encounter_id,
                "patient_id": patient_id,
                "admission_time": current_date,
                "discharge_time": discharge,
                "encounter_type": enc_type,
            })

            if rng.random() < 0.6:
                test_name, unit, lo, hi = rng.choice(_LAB_TESTS)
                labs.append({
                    "patient_id": patient_id,
                    "encounter_id": encounter_id,
                    "result_time": current_date,
                    "test_code": test_name.upper(),
                    "test_name": test_name,
                    "value_num": round(rng.uniform(lo, hi), 1),
                    "unit": unit,
                })

            if rng.random() < 0.5:
                med = rng.choice(_MEDICATIONS)
                medications.append({
                    "patient_id": patient_id,
                    "encounter_id": encounter_id,
                    "medication_time": current_date,
                    "medication_code": med[:3].upper(),
                    "medication_name": med,
                    "action": rng.choice(["initiated", "continued", "discontinued"]),
                })

    return {
        "patients": pd.DataFrame(patients),
        "encounters": pd.DataFrame(encounters),
        "diagnoses": pd.DataFrame(diagnoses),
        "labs": pd.DataFrame(labs),
        "medications": pd.DataFrame(medications),
    }


def write_synthetic_csv(output_dir: str, n_patients: int = 25, seed: int = 42) -> None:
    """Generate synthetic EMR tables and write them as CSV files to output_dir."""
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    tables = generate_synthetic_emr(n_patients=n_patients, seed=seed)
    for name, df in tables.items():
        df.to_csv(out / f"{name}.csv", index=False)
