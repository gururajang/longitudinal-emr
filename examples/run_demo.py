"""End-to-end demo using synthetic EMR data.

Generates a synthetic patient cohort, builds canonical events, runs the
data-quality report, constructs a timeline for one patient, extracts
features, and writes an interactive HTML timeline plus CSV/Parquet exports.
"""

from __future__ import annotations

from pathlib import Path

from longitudinal_emr.ingest import EMRDataset
from longitudinal_emr.quality import DataQualityReport
from longitudinal_emr.synthetic import generate_synthetic_emr
from longitudinal_emr.timeline import TimelineBuilder
from longitudinal_emr.visualize import plot_patient_timeline


def main() -> None:
    output_dir = Path(__file__).parent / "output"
    output_dir.mkdir(exist_ok=True)

    print("Generating synthetic EMR cohort...")
    tables = generate_synthetic_emr(n_patients=25, seed=42)

    dataset = EMRDataset(
        patients=tables["patients"],
        encounters=tables["encounters"],
        diagnoses=tables["diagnoses"],
        labs=tables["labs"],
        medications=tables["medications"],
    )

    print("Building canonical events_long table...")
    events = dataset.to_events()
    print(f"Total events: {len(events)}")

    print("\nRunning data-quality report...")
    report = DataQualityReport(events=events).run()
    print(report.summary())

    builder = TimelineBuilder(events=events)
    patient_ids = builder.patient_ids()
    sample_patient = patient_ids[0]
    print(f"\nBuilding timeline for {sample_patient}...")
    timeline = builder.build(sample_patient)
    print(timeline.to_frame().head(10))

    print("\nEpisodes:")
    print(timeline.episodes())

    print("\nLeakage-safe snapshot (2-year lookback from 2024-01-01):")
    snapshot = timeline.at(index_date="2024-01-01", lookback_days=730)
    print(snapshot.features())

    print("\nWriting interactive timeline HTML...")
    fig = plot_patient_timeline(
        events,
        patient_id=sample_patient,
        show_labs=["HbA1c", "eGFR"],
        show_encounters=True,
    )
    fig.write_html(str(output_dir / f"timeline_{sample_patient}.html"))

    print("Writing exports...")
    events.to_csv(output_dir / "events_long.csv", index=False)
    try:
        events.to_parquet(output_dir / "events_long.parquet", index=False)
    except Exception as exc:  # pragma: no cover
        print(f"Parquet export skipped ({exc}). Install pyarrow to enable it.")

    print(f"\nDone. Outputs written to {output_dir}")


if __name__ == "__main__":
    main()
