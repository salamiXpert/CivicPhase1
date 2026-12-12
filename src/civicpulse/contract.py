"""Safety net: the contract every loaded (clean) row must satisfy, checked with pandera.

The reason-coded checks in checks.py decide which rows are set aside. This schema re-checks the
rows that were *kept*, so a bug in a rule cannot let a bad row through unnoticed.
"""
from __future__ import annotations

import pandera.polars as pa
import polars as pl

from .config import CLOSED_STATUSES, KNOWN_ZONE_NUMBERS, OPEN_STATUSES


def clean_schema(categories: list[str]) -> pa.DataFrameSchema:
    zones = ["UNALLOCATED"] + [f"ZONE {n}" for n in KNOWN_ZONE_NUMBERS]
    return pa.DataFrameSchema(
        {
            "complaint_id": pa.Column(pl.String, nullable=False, unique=True),
            "reg_ts": pa.Column(pl.Datetime, nullable=False),
            "close_ts": pa.Column(pl.Datetime, nullable=True),
            "category": pa.Column(pl.String, pa.Check.isin(categories), nullable=False),
            "status": pa.Column(pl.String, pa.Check.isin(CLOSED_STATUSES + OPEN_STATUSES), nullable=False),
            "zone": pa.Column(pl.String, pa.Check.isin(zones), nullable=False),
            "locality": pa.Column(pl.String, nullable=False),
            "channels": pa.Column(pl.String, nullable=False),
            "file_month": pa.Column(pl.String, nullable=False),
            "raw_row_no": pa.Column(pl.Int64, nullable=False),
        },
        checks=[
            pa.Check(lambda d: d.lazyframe.select(
                pl.col("close_ts").is_null() | (pl.col("close_ts") >= pl.col("reg_ts"))),
                error="close_ts must not be earlier than reg_ts"),
            pa.Check(lambda d: d.lazyframe.select(
                pl.col("status").is_in(CLOSED_STATUSES) == pl.col("close_ts").is_not_null()),
                error="status and close_ts must agree"),
            pa.Check(lambda d: d.lazyframe.select(
                pl.col("reg_ts").dt.strftime("%Y-%m") == pl.col("file_month")),
                error="reg_ts must fall in the file month"),
        ],
        strict=False,
    )
