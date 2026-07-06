# rbac-role-engineering

Role mining over a messy 250-user entitlement dump: cluster what people actually have
into candidate roles, model the over-provisioning reduction, and surface every
Segregation-of-Duties violation — in Python and in pure SQL.

![Status](https://img.shields.io/badge/status-complete-brightgreen)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![SQL](https://img.shields.io/badge/SQL-SQLite-blue)

**Proof:** real run transcript + rendered capture in
[`evidence/local-runs/`](evidence/local-runs/); generated catalog and SoD matrix in
[`docs/sample-output/`](docs/sample-output/). Reproduces in ~1 minute, no services.

## The business problem

Access sprawls. People accumulate entitlements as they move teams, cover for colleagues,
and get one-off grants nobody ever revokes, until the average user holds far more than
their job needs and nobody can say who should have what. Role engineering is the fix:
find the entitlements that genuinely cluster by job, define a small set of roles, and
manage those instead of thousands of direct grants — while catching the toxic
combinations that let one person commit fraud unassisted. This project does exactly that
against a deliberately noisy dataset (mover debt, dormant grants, over-provisioning, and
14 planted SoD violations).

## Architecture

```mermaid
flowchart LR
    HR[HR feed CSV] --> DB[(SQLite\niam.db)]
    ENT[entitlement dump\n2,433 assignments] --> DB
    DB --> MINE[role_mining.py\ncluster by dept+title,\nprevalence threshold]
    DB --> SOD[sod_analysis.py\ntoxic-pair detection]
    DB --> SQLQ[sql/*.sql\nexcessive priv, dormant,\nSoD, orphan grants]
    MINE --> CAT[role catalog\nbirthright vs requestable]
    MINE --> OVP[over-provisioning\nmetrics ~62%]
    SOD --> MTX[SoD matrix\n5 rules, 14 violators]
```

Everything reads from one SQLite database built from the shared synthetic data, so the
Python analytics and the SQL queries agree by construction — the SoD count comes out to
14 whether you run the Python or the pure-SQL version.

## What I built

**A role miner** ([`src/role_mining.py`](src/role_mining.py)) that groups users by the
natural role axis (department + title), treats an entitlement as role *birthright* when a
tunable fraction of the group holds it (default 60%), and models what happens when
birthright grants collapse into a single role assignment per user. On the synthetic data
that's **55 candidate roles and a ~62% reduction in directly-managed assignments**, plus
26 high-risk grants flagged as falling outside any role — the over-provisioning worth
chasing by hand.

**A Segregation-of-Duties analyzer** ([`src/sod_analysis.py`](src/sod_analysis.py))
encoding five toxic combinations (AP create+approve, GL post+approve, payroll
edit+approve, provision+certify, deploy+change-approve) and finding all 14 users holding
both sides — with named remediation guidance. The matrix and rationale are in
[`docs/sample-output/sod_matrix.md`](docs/sample-output/sod_matrix.md).

**Four SQL analytics** ([`sql/`](sql/)) that an org would schedule against its identity
warehouse: excessive-privilege (users above their peer-group baseline), dormant
high-risk entitlements, SoD violations via self-join, and privileged/ownerless grants.
Standard SQL, portable off SQLite.

The reasoning is documented for review:
[role catalog methodology](docs/ROLE-CATALOG-METHODOLOGY.md) (how birthright vs
requestable is decided and why the threshold is a policy knob) and
[RBAC vs ABAC](docs/RBAC-VS-ABAC.md) (where each model breaks at scale).

## Evidence

- [`evidence/local-runs/role-mining-and-sql.png`](evidence/local-runs/role-mining-and-sql.png)
  — the miner, SoD analyzer, and pure-SQL SoD query all running, with the 14 violations listed
- [`docs/sample-output/role_mining_report.md`](docs/sample-output/role_mining_report.md) — generated catalog summary + metrics
- [`docs/sample-output/sod_matrix.md`](docs/sample-output/sod_matrix.md) — the toxic-combination matrix with named violators

## How to reproduce

[docs/EXECUTION-GUIDE.md](docs/EXECUTION-GUIDE.md) — three Python commands and four SQL
files, Python stdlib only.

## What I learned / what I'd do differently in production

The lesson that stuck: mined roles reflect what people *have*, and what people have
includes what they have *wrongly*. My first instinct was to treat high prevalence as
"correct." It isn't — the drift and the toxic access are in the input, so the miner will
happily bless them unless the SoD analysis runs alongside and the business owner
subtracts the bad before ratifying. Mining gives you a defensible first draft in an
afternoon; it does not give you a role model.

In production I'd add real clustering (hierarchical or FCA-based role mining) rather than
grouping on the title string, because titles are messy and two teams with identical
titles can have genuinely different access needs. I'd bring in usage data to
auto-demote never-used birthright candidates, wire the SoD rules into the request
pathway as a *preventive* control (block the grant that would create a violation) instead
of only detecting after the fact, and feed the ratified catalog straight into the JML
engine's role-mapping so mining and provisioning share one source of truth. And I'd run
the whole thing on a schedule, because a role model is only correct on the day you build
it.

## Related concepts

`RBAC / role mining` · `Segregation of Duties (SoD)` · `least privilege`
· `entitlement / access review` · `over-provisioning` · `SQL access analytics` · `RBAC vs ABAC`
