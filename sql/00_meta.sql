-- meta: one row of build parameters.
-- as_of is the moment the register was exported. The files do not record it, so it is taken as
-- the latest registration or close time found in the loaded data (override: --as-of).
-- Open complaints are measured up to as_of. See decision D4.
CREATE OR REPLACE TABLE meta AS
SELECT CAST('{{as_of}}' AS TIMESTAMP) AS as_of,
       TIME '{{work_start}}'          AS work_start,
       TIME '{{work_end}}'            AS work_end;
