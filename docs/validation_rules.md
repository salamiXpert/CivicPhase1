# Validation rules (R4, R5)

A row that fails is set aside with a reason code. It is not dropped and not corrected. The first
failing check in this order is the `reason_code`; every failing check is listed in `all_reasons`.
Set-aside rows are in `data/stage/rejects/month=YYYY-MM.parquet` with their line number in the raw
file (`raw_row_no`), so any of them can be found and shown. They contain no names or phone numbers.

| Order | Reason code | Meaning | Kind of check | Real data |
|---|---|---|---|---|
| 1 | `MISSING_COMP_NO` | COMP_NO blank | structure | 0 |
| 2 | `BAD_REG_DT` | REG_DT blank or in no known format | structure | 0 |
| 3 | `BAD_CLOSE_DT` | CLOSE_DT present but unreadable | structure | 0 |
| 4 | `TEST_ROW` | COMP_TYPE is TEST (rule 6) | valid value | 102 |
| 5 | `DUPLICATE_COMP_NO` | another copy of this complaint was kept (rule 7) | sense | 798 |
| 6 | `UNKNOWN_CATEGORY` | COMP_TYPE not in `config/type_map.csv` | valid value | 0 |
| 7 | `UNKNOWN_STATUS` | not OPEN, IN PROGRESS, RESOLVED, CLOSED | valid value | 0 |
| 8 | `UNKNOWN_ZONE` | not blank and not a known zone | valid value | 0 |
| 9 | `CLOSE_BEFORE_REG` | closed before opened | sense | 343 |
| 10 | `CLOSED_WITHOUT_CLOSE_DT` | RESOLVED/CLOSED with no close time | sense | 0 |
| 11 | `OPEN_WITH_CLOSE_DT` | OPEN/IN PROGRESS with a close time | sense | 0 |
| 12 | `REG_OUTSIDE_FILE_MONTH` | registered outside the file's month, after any coded correction | sense | 0 |

**Normalised, not set aside** (raw value kept beside the clean one): three date formats; category
spellings; zone spellings (`Z-04`, `ZONE-4`, `Zone 4`); status case; locality spellings. A blank
zone becomes `UNALLOCATED` (rule 5).

**Safety net.** After the rules run, the rows that were kept are checked against a pandera schema
(`contract.py`): unique complaint numbers, valid category/status/zone, close not before open,
status agrees with close time, registration inside the file month. If this fails, nothing is
written and the load is logged as FAILED.

**Counts check.** For every file, rows read = rows loaded + rows set aside, checked in the loader
before anything is written, and again by `python -m civicpulse check` against the files on disk.
