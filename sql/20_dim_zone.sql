-- dim_zone: zone as recorded, plus zone_reporting.
-- Zone 7 was split into ZONE 7A and ZONE 7B from April 2026. zone_reporting folds 7A and 7B back
-- into ZONE 7 so the twelve months can be compared like with like. Pending the client's mapping
-- (decision D6).
CREATE OR REPLACE TABLE dim_zone AS
SELECT zone,
       regexp_replace(zone, '^(ZONE [0-9]+)[AB]$', '\1') AS zone_reporting,
       CASE WHEN zone = 'UNALLOCATED' THEN 999
            ELSE CAST(regexp_extract(zone, '([0-9]+)', 1) AS INTEGER) END AS zone_no
FROM (SELECT DISTINCT zone FROM read_parquet('{{clean_glob}}', union_by_name = true))
ORDER BY zone_no, zone;
