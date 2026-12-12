"""Row-level normalisation and validation (requirements R4, R5).

Every row ends up in exactly one of two places: loaded (clean) or set aside (rejects, with a
reason code). Nothing is dropped and nothing is silently corrected: a correction is either a
documented normalisation (the raw value is kept next to the clean one) or a coded correction
from config/corrections.csv, flagged on every affected row.
"""
from __future__ import annotations

from dataclasses import dataclass

import polars as pl

from .config import (CLOSED_STATUSES, KNOWN_ZONE_NUMBERS, OPEN_STATUSES, PII_COLUMNS,
                      STATUS_MAP)

TS_FORMATS = ["%d-%m-%Y %H:%M", "%d/%m/%y %I:%M %p", "%Y-%m-%dT%H:%M:%S"]

# Reason codes in priority order: the first failing check is the primary reason_code.
REASONS: dict[str, str] = {
    "MISSING_COMP_NO": "COMP_NO is blank",
    "BAD_REG_DT": "REG_DT is blank or not in any known date format",
    "BAD_CLOSE_DT": "CLOSE_DT is present but not in any known date format",
    "TEST_ROW": "COMP_TYPE is TEST: not a complaint (business rule 6)",
    "DUPLICATE_COMP_NO": "Another copy of this COMP_NO was kept; same complaint logged twice (rule 7)",
    "UNKNOWN_CATEGORY": "COMP_TYPE is not in config/type_map.csv",
    "UNKNOWN_STATUS": "STATUS is not OPEN, IN PROGRESS, RESOLVED or CLOSED",
    "UNKNOWN_ZONE": "ZONE is not blank and not a known zone",
    "CLOSE_BEFORE_REG": "CLOSE_DT is earlier than REG_DT",
    "CLOSED_WITHOUT_CLOSE_DT": "STATUS is RESOLVED/CLOSED but CLOSE_DT is blank",
    "OPEN_WITH_CLOSE_DT": "STATUS is OPEN/IN PROGRESS but CLOSE_DT is present",
    "REG_OUTSIDE_FILE_MONTH": "REG_DT falls outside the month of the file (after any coded correction)",
}


@dataclass(frozen=True)
class Maps:
    type_map: dict[str, str]
    locality_map: dict[str, str]


def load_maps(config_dir) -> Maps:
    t = pl.read_csv(config_dir / "type_map.csv", infer_schema=False)
    loc = pl.read_csv(config_dir / "locality_map.csv", infer_schema=False)
    return Maps(dict(zip(t["raw_key"], t["category"])), dict(zip(loc["key"], loc["locality"])))


def parse_ts(col: str) -> pl.Expr:
    c = pl.col(col)
    return pl.coalesce([c.str.to_datetime(f, strict=False, time_unit="us") for f in TS_FORMATS])


def _zone_expr() -> pl.Expr:
    z = pl.col("zone_raw").str.to_uppercase()
    num = z.str.extract(r"^(?:ZONE|Z)[\s-]*0*(\d{1,2}[AB]?)$", 1)
    return (
        pl.when(z == "").then(pl.lit("UNALLOCATED"))  # business rule 5
        .when(num.is_in(KNOWN_ZONE_NUMBERS)).then(pl.concat_str([pl.lit("ZONE "), num]))
        .otherwise(None)
    )


def prepare(raw: pl.DataFrame, file_month: str, source_file: str, maps: Maps,
            shift_minutes: int = 0, correction_code: str | None = None) -> pl.DataFrame:
    """Normalise a raw monthly frame and attach reason columns. Returns every input row."""
    # polars reads blank CSV cells as null; the register means "blank", so make that explicit
    s = lambda c: pl.col(c).fill_null("").str.strip_chars()
    d = (
        raw.drop(PII_COLUMNS)  # personal data is gone before anything else happens
        .with_row_index("raw_row_no", offset=2)  # line number in the raw file (header = line 1)
        .select(
            pl.col("raw_row_no").cast(pl.Int64),
            s("COMP_NO").alias("comp_no"),
            s("REG_DT").alias("reg_dt_raw"),
            s("CLOSE_DT").alias("close_dt_raw"),
            s("COMP_TYPE").alias("comp_type_raw"),
            s("ZONE").alias("zone_raw"),
            s("STATUS").alias("status_raw"),
            s("SOURCE").str.to_uppercase().alias("source_raw"),
            s("LOCALITY").alias("locality_raw"),
            s("RESOLVED_DT").alias("resolved_dt_raw"),
        )
    )
    shift = pl.duration(minutes=shift_minutes)
    d = d.with_columns(
        (parse_ts("reg_dt_raw") + shift).alias("reg_ts"),
        (parse_ts("close_dt_raw") + shift).alias("close_ts"),
        parse_ts("resolved_dt_raw").alias("resolved_ts"),
        pl.col("comp_type_raw").str.to_uppercase()
        .replace_strict(maps.type_map, default=None, return_dtype=pl.String).alias("category"),
        pl.col("status_raw").str.to_uppercase()
        .replace_strict(STATUS_MAP, default=None, return_dtype=pl.String).alias("status"),
        _zone_expr().alias("zone"),
        pl.col("locality_raw").str.to_lowercase().str.replace_all(r"\s+", "")
        .replace_strict(maps.locality_map, default=None, return_dtype=pl.String).alias("_loc"),
    ).with_columns(
        pl.coalesce([pl.col("_loc"), pl.col("locality_raw").str.to_titlecase()]).alias("locality"),
        pl.lit(correction_code if shift_minutes else None, dtype=pl.String).alias("correction_code"),
    )

    # Duplicates: among non-TEST rows, the first copy in file order is kept (rule 7).
    d = d.with_columns((pl.col("category") != "TEST").fill_null(True).alias("_cand"))
    d = d.with_columns(
        (pl.col("_cand") & (pl.col("comp_no") != "")
         & (pl.int_range(pl.len()).over(["comp_no", "_cand"]) > 0)).alias("_dup")
    )
    channels = (
        d.filter(pl.col("_cand") & (pl.col("comp_no") != ""))
        .group_by("comp_no").agg(pl.col("source_raw").unique().sort().str.join("|").alias("channels"))
    )
    d = d.join(channels, on="comp_no", how="left").sort("raw_row_no")
    d = d.with_columns(pl.col("channels").fill_null(pl.col("source_raw")))

    checks = [
        ("MISSING_COMP_NO", pl.col("comp_no") == ""),
        ("BAD_REG_DT", pl.col("reg_ts").is_null()),
        ("BAD_CLOSE_DT", (pl.col("close_dt_raw") != "") & pl.col("close_ts").is_null()),
        ("TEST_ROW", pl.col("category") == "TEST"),
        ("DUPLICATE_COMP_NO", pl.col("_dup")),
        ("UNKNOWN_CATEGORY", pl.col("category").is_null()),
        ("UNKNOWN_STATUS", pl.col("status").is_null()),
        ("UNKNOWN_ZONE", pl.col("zone").is_null()),
        ("CLOSE_BEFORE_REG", pl.col("close_ts") < pl.col("reg_ts")),
        ("CLOSED_WITHOUT_CLOSE_DT", pl.col("status").is_in(CLOSED_STATUSES) & (pl.col("close_dt_raw") == "")),
        ("OPEN_WITH_CLOSE_DT", pl.col("status").is_in(OPEN_STATUSES) & (pl.col("close_dt_raw") != "")),
        ("REG_OUTSIDE_FILE_MONTH", pl.col("reg_ts").dt.strftime("%Y-%m") != file_month),
    ]
    assert [c for c, _ in checks] == list(REASONS), "checks and REASONS must stay in step"
    hits = [pl.when(e.fill_null(False)).then(pl.lit(code)) for code, e in checks]
    return d.with_columns(
        pl.coalesce(hits).alias("reason_code"),
        pl.concat_list(hits).list.drop_nulls().list.join("|").alias("all_reasons"),
        pl.lit(file_month).alias("file_month"),
        pl.lit(source_file).alias("source_file"),
    )


CLEAN_COLUMNS = [
    "comp_no", "reg_ts", "close_ts", "resolved_ts", "category", "status", "zone", "locality",
    "channels", "correction_code", "comp_type_raw", "zone_raw", "status_raw", "locality_raw",
    "file_month", "source_file", "raw_row_no",
]
REJECT_COLUMNS = [
    "raw_row_no", "source_file", "file_month", "comp_no", "reason_code", "all_reasons",
    "reg_dt_raw", "close_dt_raw", "comp_type_raw", "zone_raw", "status_raw", "source_raw",
    "locality_raw",
]


def split(prepared: pl.DataFrame) -> tuple[pl.DataFrame, pl.DataFrame]:
    ok = pl.col("reason_code").is_null()
    clean = prepared.filter(ok).select(CLEAN_COLUMNS).rename({"comp_no": "complaint_id"})
    rejects = prepared.filter(~ok).select(REJECT_COLUMNS)
    return clean, rejects
