# Interview Defense Notes — rbac-role-engineering

## Whiteboard: the mining pipeline (~60s)

```
 entitlement dump (users x entitlements, with noise)
        │  group by (department, job_title) = candidate role
        ▼
 for each role group:
   entitlement prevalence = (# members holding it) / (group size)
   prevalence >= 60%  --> BIRTHRIGHT (comes with the job)
   prevalence <  60%  --> REQUESTABLE (needs approval, review scrutiny)
        │
        ├─► over-provisioning math: today = every direct grant;
        │     after = residual (non-birthright) + 1 role per user
        │     reduction ≈ 62%
        └─► SoD overlay: any user holding both sides of a toxic pair = violation
```

## Q1. What is role mining and how did you approach it?
Bottom-up discovery of roles from actual entitlement data, tempered top-down by the
business. I grouped users by department+title (the natural role axis) and treated an
entitlement as role birthright when a high fraction of the group holds it — the
bottom-up signal that it comes with the job. Everything below threshold is requestable.
Then I model the reduction: collapse birthright into one role assignment per user and
count what's left. ~62% fewer directly-managed assignments on the test data.

## Q2. Your mined roles include a toxic combination. Isn't that a bug?
It's the whole point, and it's why SoD runs alongside mining. The Payroll Manager role
in this data carries both payroll edit and approve — the miner faithfully reports what
the org actually granted, toxic access included. Mining reflects reality, and reality
has drift and bad grants in it. The output is a *candidate* catalog; the SoD analysis
flags the roles that must be split before anyone ratifies them. A miner that hid the
toxic access would be the dangerous one.

## Q3. Why 60%? What happens if you move it?
It's a dial between two failures. Too low and you bless over-provisioning as birthright —
launder the problem. Too high and nothing qualifies, so everything routes through access
requests and you've built bureaucracy without roles. 60% is a defensible start; I re-run
at 0.7 to show the business owner the trade, and the output gives per-entitlement
prevalence so they can make the call entitlement by entitlement. It's a policy knob, not
a constant.

## Q4. Birthright vs requestable — define and give the governance consequence.
Birthright = comes automatically with the role, provisioned by automation at hire with
no ticket (my JML engine grants it). Requestable = some members legitimately need it,
not all, so it goes through request+approval and it's the first thing an access review
looks at. The split determines what gets automated vs what stays human-gated — that's
the governance payload of the whole exercise.

## Q5. Walk me through detecting SoD violations in SQL.
Self-join the assignments table on the SoD tag. Tag each entitlement with its conflict
class (AP-CREATE, AP-APPROVE, etc.), then join the tagged set to itself on same-employee
where one side is tag A and the other tag B. A row back means that employee holds both
sides of the toxic pair. Five rules, one query, 14 violators — same answer as the Python
version, which is the point: this runs as a scheduled query in a real warehouse, not a
script someone remembers to execute.

## Q6. RBAC or ABAC?
RBAC as the backbone, ABAC at the edges. RBAC for stable job-driven access — reviewable,
maps to certifications, clean revocation. Its failure mode is role explosion when access
depends on location/project/clearance. ABAC for exactly that context — "only during a
change window," "only your own cost center," step-up MFA on unmanaged device (Conditional
Access IS ABAC). ABAC's failure mode is that you can't cheaply answer "who has access,"
which is the question auditors ask constantly — so RBAC stays load-bearing.

## Q7. What's the limitation of your approach and how would you fix it in production?
Grouping on the title *string* is crude — titles are messy and two teams with the same
title can need different access. Production would use real clustering (hierarchical or
Formal Concept Analysis role mining) and layer in usage data to auto-demote never-used
birthright candidates. I'd also make SoD *preventive* — block the grant that would create
a violation at request time — instead of only detecting it after, and feed the ratified
catalog into the JML role-mapping so mining and provisioning share one source of truth.

## Rapid-fire
- 250 users, 2,433 assignments, 55 candidate roles, ~62% reduction, 26 high-risk outliers, 14 SoD violations.
- Prevalence threshold default 0.6, tunable via --threshold.
- Five SoD rules: AP create+approve, GL post+approve, payroll edit+approve, provision+certify, deploy+change-approve.
- "Mining finds what people HAVE, which includes what they have WRONGLY" — the one-liner.
- SoD in SQL = self-join on conflict tag, same employee, tag A × tag B.
