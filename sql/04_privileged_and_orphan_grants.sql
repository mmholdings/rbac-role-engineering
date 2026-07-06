-- 04_privileged_and_orphan_grants.sql
-- Two governance queries auditors reliably ask for.
-- Run: sqlite3 out/iam.db < sql/04_privileged_and_orphan_grants.sql

-- (a) Everyone holding a critical-risk entitlement, and how they got it.
--     Direct/legacy assignment of a critical entitlement (assigned_by unknown)
--     is the scariest row - nobody owns the decision.
SELECT '== critical-risk holders ==' AS section;
SELECT a.upn, a.department, a.job_title,
       a.entitlement_name, a.assignment_type, a.assigned_by
FROM assignments a
WHERE a.risk_level = 'critical'
ORDER BY (a.assignment_type = 'direct-legacy') DESC, a.entitlement_name, a.upn;

-- (b) Legacy/direct grants with no accountable owner. In a governed model every
--     grant traces to a role or an approver; assigned_by = 'unknown-pre-2024'
--     means the grant predates governance and nobody can say why it exists.
SELECT '== ownerless (pre-governance) grants ==' AS section;
SELECT a.assigned_by,
       a.risk_level,
       COUNT(*) AS grant_count,
       GROUP_CONCAT(DISTINCT a.entitlement_name) AS entitlements
FROM assignments a
WHERE a.assignment_type = 'direct-legacy'
GROUP BY a.assigned_by, a.risk_level
ORDER BY (a.risk_level='critical') DESC, (a.risk_level='high') DESC, grant_count DESC;
