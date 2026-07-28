"""Data-quality checks for canonical events_long tables."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

import pandas as pd


@dataclass
class DataQualityReport:
    """Runs standard EMR data-quality checks and stores findings."""

    events: pd.DataFrame
    issues: List[dict] = field(default_factory=list)

    def run(self) -> "DataQualityReport":
        self.issues = []
        self._check_missing_event_time()
        self._check_end_before_start()
        self._check_duplicate_events()
        self._check_unmapped_codes()
        return self

    def _add(self, check: str, count: int, detail: str) -> None:
        if count > 0:
            self.issues.append({"check": check, "count": int(count), "detail": detail})

    def _check_missing_event_time(self) -> None:
        missing = self.events["event_time"].isna().sum()
        self._add("missing_event_time", missing, "Rows with null event_time")

    def _check_end_before_start(self) -> None:
        if "event_end_time" not in self.events.columns:
            return
        mask = self.events["event_end_time"].notna() & (
            self.events["event_end_time"] < self.events["event_time"]
        )
        self._add(
            "end_before_start",
            mask.sum(),
            "Rows where event_end_time precedes event_time",
        )

    def _check_duplicate_events(self) -> None:
        subset = ["patient_id", "event_time", "event_type", "concept_code"]
        subset = [c for c in subset if c in self.events.columns]
        dupes = self.events.duplicated(subset=subset, keep=False).sum()
        self._add("duplicate_events", dupes, "Rows duplicated on key clinical fields")

    def _check_unmapped_codes(self) -> None:
        if "concept_code" not in self.events.columns:
            return
        clinical = self.events[self.events["event_type"].isin(["diagnosis", "lab", "medication"])]
        missing_codes = clinical["concept_code"].isna().sum()
        self._add(
            "unmapped_codes",
            missing_codes,
            "Diagnosis/lab/medication rows missing a concept_code",
        )

    def to_frame(self) -> pd.DataFrame:
        if not self.issues:
            return pd.DataFrame(columns=["check", "count", "detail"])
        return pd.DataFrame(self.issues)

    def summary(self) -> str:
        if not self.issues:
            return "No data-quality issues detected."
        lines = [f"{i['check']}: {i['count']} ({i['detail']})" for i in self.issues]
        return "\n".join(lines)
