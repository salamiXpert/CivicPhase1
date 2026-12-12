"""Paths and constants. Business constants here are documented in docs/decision_log.md."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SQL_DIR = ROOT / "sql"

EXPECTED_COLUMNS = [
    "COMP_NO", "REG_DT", "CLOSE_DT", "COMP_TYPE", "ZONE", "STATUS",
    "SOURCE", "CONSUMER", "MOBILE", "LOCALITY", "RESOLVED_DT",
]
# Annexure A.3: personal data is dropped the moment the file is read and never written anywhere.
PII_COLUMNS = ["CONSUMER", "MOBILE"]

FILENAME_RE = r"^KJSL_complaints_(\d{4})_(\d{2})\.csv$"
TARGETS_FILENAME = "KJSL_complaints_targets.csv"

# Business rule 3: working hours are 10:00 to 17:30, Monday to Saturday.
WORK_START = "10:00:00"
WORK_END = "17:30:00"

CLOSED_STATUSES = ["CLOSED", "RESOLVED"]
OPEN_STATUSES = ["OPEN", "IN PROGRESS"]
STATUS_MAP = {s: s for s in CLOSED_STATUSES + OPEN_STATUSES}
KNOWN_ZONE_NUMBERS = [str(i) for i in range(1, 13)] + ["7A", "7B"]

PIPELINE_VERSION = "1.0.0"


def config_dir() -> Path:
    return Path(os.environ.get("CIVICPULSE_CONFIG", ROOT / "config"))


def data_dir() -> Path:
    return Path(os.environ.get("CIVICPULSE_DATA", ROOT / "data"))
