-- 02_dormant_entitlements.sql
-- Entitlements granted but not used in 90+ days (or never used). Dormant access
-- is pure risk with no offsetting business value - it's the low-hanging fruit of
-- any access review and the easiest revocation to defend. High-risk dormant
-- grants are the priority.
--
-- The dataset's "as of" date is 2026-07-01; last_used_date is blank for never-used.
-- Run: sqlite3 out/iam.db < sql/02_dormant_entitlements.sql

SELECT a.upn, a.department, a.job_title,
       a.entitlement_name, a.risk_level, a.assignment_type,
       COALESCE(NULLIF(a.last_used_date, ''), 'NEVER') AS last_used,
       CASE
           WHEN a.last_used_date = '' THEN 9999
           ELSE CAST(julianday('2026-07-01') - julianday(a.last_used_date) AS INT)
       END AS days_since_use
FROM assignments a
WHERE (a.last_used_date = ''
       OR julianday('2026-07-01') - julianday(a.last_used_date) > 90)
  AND a.risk_level IN ('high', 'critical')     -- lead with the grants that matter
ORDER BY days_since_use DESC, a.risk_level DESC
LIMIT 40;
