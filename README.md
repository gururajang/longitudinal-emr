# longitudinal-emr

Build auditable longitudinal patient timelines from tabular EMR data.

`longitudinal-emr` converts heterogeneous EMR extracts (patients, encounters,
diagnoses, labs, medications) into a canonical long-format event table, then
constructs per-patient chronological timelines, care episodes, leakage-safe
lookback/outcome windows, and trajectory features suitable for descriptive
analysis, multi-state modelling, and ML pipelines.

## Why

EMR data usually arrives as separate tables with inconsistent naming and
granularity. Analysts need a single ordered view of what happened to a
patient over time, alongside safeguards that prevent future information
from leaking into features used to predict past or present outcomes.

## Key features

- Configuration-driven mapping layer (YAML) so source column names and file
  layouts can vary by hospital or extract without touching package code
- Canonical `events_long` schema validated with Pydantic
- Automated data-quality report (missing dates, admission/discharge order,
  duplicate events, unmapped codes)
- Per-patient timeline construction
- Encounter/episode grouping
- Leakage-safe index-date, lookback-window, and outcome-window utilities
- Core trajectory features: utilisation, lab recency/trend, condition
  burden, medication changes
- Interactive Plotly patient-timeline visualisation
- CSV/Parquet export
- Synthetic EMR data generator for safe local development

## Installation

```bash
pip install longitudinal-emr
```

For local development:

```bash
git clone https://github.com/gururajang/longitudinal-emr.git
cd longitudinal-emr
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -e ".[dev]"
```

## Quick start (synthetic data)

```bash
python examples/run_demo.py
```

This generates a synthetic diabetes/COPD patient cohort, builds the
canonical event table, runs the data-quality report, constructs timelines
and features, and writes an interactive HTML timeline plus CSV/Parquet
exports to `examples/output/`.

## Quick start (your own data via mapping.yml)

```python
from longitudinal_emr import dataset_from_mapping

dataset = dataset_from_mapping("mapping.yml", data_dir="./deidentified_extract")
events = dataset.to_events()
```

See `examples/mapping.yml` for the template mapping source columns and
filenames to the canonical schema.

## Project layout

```text
src/longitudinal_emr/
  schemas/      canonical event + validation models
  ingest/       CSV/Parquet/mapping-driven loaders
  transform/    standardisation, deduplication, temporal utilities
  timeline/     timeline + episode builders, window utilities
  features/     utilisation, labs, medications, trajectory features
  visualize/    interactive Plotly timeline
  synthetic/    synthetic EMR data generator
```

## Data privacy

This repository ships only synthetic example data. Never commit real
patient-level EMR extracts, internal code lists, or de-identified hospital
data to this public repository.

## License

Apache License 2.0. See `LICENSE`.
