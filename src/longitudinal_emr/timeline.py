"""Timeline construction: per-patient chronological views, episodes, and
leakage-safe lookback/outcome window utilities.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta

import pandas as pd


@dataclass
class PatientTimeline:
    """A single patient's chronological event history."""

    patient_id: str
    events: pd.DataFrame

    def to_frame(self) -> pd.DataFrame:
        return self.events.sort_values("event_time").reset_index(drop=True)

    def episodes(self) -> pd.DataFrame:
        """Group encounter events into admission/discharge episodes."""
        enc = self.events[self.events["event_type"] == "encounter"].copy()
        if enc.empty:
            return pd.DataFrame(
                columns=["encounter_id", "start", "end", "encounter_type", "n_events"]
            )
        enc = enc.sort_values("event_time")
        rows = []
        for _, row in enc.iterrows():
            start = row["event_time"]
            end = row.get("event_end_time") or start
            related = self.events[self.events["encounter_id"] == row["encounter_id"]]
            rows.append({
                "encounter_id": row["encounter_id"],
                "start": start,
                "end": end,
                "encounter_type": row.get("concept_name"),
                "n_events": len(related),
            })
        return pd.DataFrame(rows)

    def at(self, index_date: str, lookback_days: int, include_same_day: bool = False) -> "PatientSnapshot":
        """Return a leakage-safe snapshot: events within the lookback window
        strictly before (or on, if include_same_day) the index date.
        """
        index_ts = pd.Timestamp(index_date)
        window_start = index_ts - timedelta(days=lookback_days)
        mask = self.events["event_time"] >= window_start
        if include_same_day:
            mask &= self.events["event_time"] <= index_ts
        else:
            mask &= self.events["event_time"] < index_ts
        window_events = self.events[mask].copy()
        return PatientSnapshot(
            patient_id=self.patient_id,
            index_date=index_ts,
            lookback_days=lookback_days,
            events=window_events,
        )

    def outcome(self, start: str, end: str, definition: str = "any_encounter") -> bool:
        """Return whether the outcome definition is met within [start, end]."""
        start_ts = pd.Timestamp(start)
        end_ts = pd.Timestamp(end)
        window = self.events[
            (self.events["event_time"] >= start_ts) & (self.events["event_time"] <= end_ts)
        ]
        if definition == "any_encounter":
            return bool((window["event_type"] == "encounter").any())
        if definition == "acsc_hospitalisation":
            enc = window[window["event_type"] == "encounter"]
            return bool(
                enc["concept_name"].astype(str).str.contains(
                    "Emergency|Inpatient", case=False, na=False
                ).any()
            )
        raise ValueError(f"Unknown outcome definition: {definition}")


@dataclass
class PatientSnapshot:
    """A leakage-safe snapshot of a patient's history before an index date."""

    patient_id: str
    index_date: pd.Timestamp
    lookback_days: int
    events: pd.DataFrame

    def features(self) -> dict:
        from .features import basic_trajectory_features

        return basic_trajectory_features(self.events)


@dataclass
class TimelineBuilder:
    """Builds PatientTimeline objects from the canonical events_long table."""

    events: pd.DataFrame

    def build(self, patient_id: str) -> PatientTimeline:
        patient_events = self.events[self.events["patient_id"] == str(patient_id)].copy()
        return PatientTimeline(patient_id=str(patient_id), events=patient_events)

    def patient_ids(self) -> list:
        return sorted(self.events["patient_id"].unique().tolist())

    def build_all(self) -> dict:
        return {pid: self.build(pid) for pid in self.patient_ids()}
