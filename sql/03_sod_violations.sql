-- 03_sod_violations.sql
-- Segregation-of-Duties violations in pure SQL: users holding BOTH sides of a
-- toxic entitlement pair. This mirrors src/sod_analysis.py but proves the same
-- finding is expressible in SQL - which matters, because in a real org this runs
-- as a scheduled query against the IGA/warehouse tables, not a Python script.
--
-- Self-join on the assignments table by SoD tag: a user with an AP-CREATE-tagged
-- entitlement AND an AP-APPROVE-tagged entitlement is a "SoD-1" violator, etc.
-- Run: sqlite3 out/iam.db < sql/03_sod_violations.sql

WITH tagged AS (
    SELECT a.employee_id, a.upn, a.department, a.job_title,
           e.sod_tag, e.entitlement_name
    FROM assignments a
    JOIN entitlements e ON e.entitlement_id = a.entitlement_id
    WHERE e.sod_tag <> ''
),
rules(rule, tag_a, tag_b) AS (
    VALUES
      ('SoD-1 AP vendor fraud',      'SOD-AP-CREATE',  'SOD-AP-APPROVE'),
      ('SoD-2 Journal concealment',  'SOD-GL-POST',    'SOD-GL-APPROVE'),
      ('SoD-3 Payroll manipulation', 'SOD-PAY-EDIT',   'SOD-PAY-APPROVE'),
      ('SoD-4 Self-certification',   'SOD-PROVISION',  'SOD-CERTIFY'),
      ('SoD-5 Change control bypass','SOD-DEPLOY',     'SOD-CHANGE-APPROVE')
)
SELECT r.rule,
       ta.upn,
       ta.department,
       ta.job_title,
       ta.entitlement_name AS holds_left,
       tb.entitlement_name AS holds_right
FROM rules r
JOIN tagged ta ON ta.sod_tag = r.tag_a
JOIN tagged tb ON tb.sod_tag = r.tag_b AND tb.employee_id = ta.employee_id
ORDER BY r.rule, ta.upn;
