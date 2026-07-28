"""Core trajectory feature extraction: utilisation, labs, medications,
condition burden. Designed to run on a leakage-safe event window.
"""

from __future__ import annotations

import pandas as pd


def utilisation_features(events: pd.DataFrame) -> dict:
    enc = events[events["event_type"] == "encounter"]
    ed = enc[enc["concept_name"].astype(str).str.contains("Emergency", case=False, na=False)]
    inpatient = enc[enc["concept_name"].astype(str).str.contains("Inpatient", case=False, na=False)]
    return {
        "n_encounters": int(len(enc)),
        "n_ed_visits": int(len(ed)),
        "n_inpatient_admissions": int(len(inpatient)),
    }


def lab_features(events: pd.DataFrame) -> dict:
    labs = events[events["event_type"] == "lab"].copy()
    if labs.empty:
        return {"n_labs": 0}
    labs = labs.sort_values("event_time")
    last_by_test = labs.groupby("concept_name").tail(1)
    out = {"n_labs": int(len(labs))}
    for _, row in last_by_test.iterrows():
        name = str(row["concept_name"]).replace(" ", "_").lower()
        out[f"last_{name}"] = row.get("value_num")
    return out


def medication_features(events: pd.DataFrame) -> dict:
    meds = events[events["event_type"] == "medication"]
    if meds.empty:
        return {"n_medication_events": 0, "n_unique_medications": 0}
    return {
        "n_medication_events": int(len(meds)),
        "n_unique_medications": int(meds["concept_name"].nunique()),
    }


def condition_burden_features(events: pd.DataFrame) -> dict:
    dx = events[events["event_type"] == "diagnosis"]
    return {
        "n_diagnoses": int(len(dx)),
        "n_unique_conditions": int(dx["concept_name"].nunique()) if not dx.empty else 0,
    }


def basic_trajectory_features(events: pd.DataFrame) -> dict:
    """Combine all core feature groups into a single flat dict."""
    features = {}
    features.update(utilisation_features(events))
    features.update(lab_features(events))
    features.update(medication_features(events))
    features.update(condition_burden_features(events))
    return features
