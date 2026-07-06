-- 01_excessive_privilege.sql
-- Users carrying far more entitlements than their department/title peers.
-- The idea: compute each user's entitlement count, compare to the median for
-- their (department, job_title) peer group, and surface the ones well above it.
-- These are the first names an access review should scrutinize.
--
-- SQLite has no MEDIAN(), so the peer baseline here is the peer-group AVERAGE,
-- which is fine for ranking. Run: sqlite3 out/iam.db < sql/01_excessive_privilege.sql

WITH counts AS (
    SELECT u.employee_id, u.upn, u.department, u.job_title,
           COUNT(a.entitlement_id) AS ent_count
    FROM users u
    LEFT JOIN assignments a ON a.employee_id = u.employee_id
    WHERE u.status = 'Active'
    GROUP BY u.employee_id
),
peer AS (
    SELECT department, job_title,
           AVG(ent_count) AS peer_avg,
           COUNT(*)       AS peer_n
    FROM counts
    GROUP BY department, job_title
)
SELECT c.upn, c.department, c.job_title,
       c.ent_count,
       ROUND(p.peer_avg, 1)        AS peer_avg,
       p.peer_n                    AS peers,
       ROUND(c.ent_count - p.peer_avg, 1) AS over_peer
FROM counts c
JOIN peer p ON p.department = c.department AND p.job_title = c.job_title
WHERE p.peer_n >= 3                         -- only compare where a real peer group exists
  AND c.ent_count > p.peer_avg + 3          -- 3+ entitlements above the peer average
ORDER BY over_peer DESC
LIMIT 25;
