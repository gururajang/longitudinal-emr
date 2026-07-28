"""Basic tests for the longitudinal-emr pipeline using synthetic data."""

from longitudinal_emr.ingest import EMRDataset
from longitudinal_emr.quality import DataQualityReport
from longitudinal_emr.synthetic import generate_synthetic_emr
from longitudinal_emr.timeline import TimelineBuilder


def _build_events():
    tables = generate_synthetic_emr(n_patients=5, seed=1)
    dataset = EMRDataset(
        patients=tables["patients"],
        encounters=tables["encounters"],
        diagnoses=tables["diagnoses"],
        labs=tables["labs"],
        medications=tables["medications"],
    )
    return dataset.to_events()


def test_synthetic_generation_produces_all_tables():
    tables = generate_synthetic_emr(n_patients=5, seed=1)
    assert set(tables.keys()) == {
        "patients",
        "encounters",
        "diagnoses",
        "labs",
        "medications",
    }
    assert len(tables["patients"]) == 5


def test_events_long_has_expected_columns():
    events = _build_events()
    expected = {
        "patient_id",
        "event_id",
        "event_time",
        "event_type",
        "concept_name",
    }
    assert expected.issubset(set(events.columns))
    assert len(events) > 0


def test_events_are_sorted_per_patient():
    events = _build_events()
    for patient_id, group in events.groupby("patient_id"):
        times = group["event_time"].tolist()
        assert times == sorted(times)


def test_data_quality_report_runs_without_error():
    events = _build_events()
    report = DataQualityReport(events=events).run()
    frame = report.to_frame()
    assert "check" in frame.columns or frame.empty


def test_timeline_builder_builds_patient_timeline():
    events = _build_events()
    builder = TimelineBuilder(events=events)
    patient_ids = builder.patient_ids()
    assert len(patient_ids) == 5

    timeline = builder.build(patient_ids[0])
    frame = timeline.to_frame()
    assert (frame["patient_id"] == patient_ids[0]).all()


def test_leakage_safe_snapshot_excludes_future_events():
    events = _build_events()
    builder = TimelineBuilder(events=events)
    patient_id = builder.patient_ids()[0]
    timeline = builder.build(patient_id)

    snapshot = timeline.at(index_date="2023-01-01", lookback_days=365)
    assert (snapshot.events["event_time"] < snapshot.index_date).all()
