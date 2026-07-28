"""longitudinal-emr: build auditable longitudinal patient timelines from tabular EMR data."""

from .ingest import EMRDataset, dataset_from_mapping
from .timeline import TimelineBuilder
from .quality import DataQualityReport

__version__ = "0.1.1"

__all__ = [
    "EMRDataset",
    "dataset_from_mapping",
    "TimelineBuilder",
    "DataQualityReport",
    "__version__",
]
