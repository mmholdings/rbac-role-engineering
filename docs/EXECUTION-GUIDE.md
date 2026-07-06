# Execution Guide — RBAC Role Engineering

Pure local analysis. Python 3.10+ standard library only (sqlite3 ships with Python).
No services, no credentials, ~1 minute end to end.

```
# 1. Load the synthetic HR + entitlement data into SQLite
python3 src/load_to_sqlite.py            # builds out/iam.db

# 2. Mine candidate roles + model the over-provisioning reduction
python3 src/role_mining.py               # writes out/role_catalog.json, overprovisioning.json, role_mining_report.md
python3 src/role_mining.py --threshold 0.7   # re-run at a stricter birthright bar

# 3. Segregation-of-Duties analysis
python3 src/sod_analysis.py              # writes out/sod_matrix.md, sod_violations.json/.csv
```

Run the SQL analytics against the database. With the sqlite3 CLI:

```
sqlite3 out/iam.db < sql/01_excessive_privilege.sql
sqlite3 out/iam.db < sql/02_dormant_entitlements.sql
sqlite3 out/iam.db < sql/03_sod_violations.sql
sqlite3 out/iam.db < sql/04_privileged_and_orphan_grants.sql
```

No sqlite3 binary handy? Every query is a single statement, so Python runs them too:

```
python3 - <<'PY'
import sqlite3
con = sqlite3.connect("out/iam.db")
body = "\n".join(l for l in open("sql/03_sod_violations.sql") if not l.strip().startswith("--"))
for row in con.execute(body):
    print(row)
PY
```

## Expected results (deterministic — seeded data)

- `load_to_sqlite.py`: users=250, entitlements=49, assignments=2433
- `role_mining.py` (0.6): 55 candidate roles, ~62% reduction, 26 high-risk outliers
- `sod_analysis.py`: 5 rules, 14 violations across 14 users
- `03_sod_violations.sql`: the same 14 violations, proving the finding in pure SQL

## What to read after running

- `out/role_mining_report.md` — the over-provisioning story and largest roles
- `out/sod_matrix.md` — the toxic-combination matrix with named violators
- `docs/ROLE-CATALOG-METHODOLOGY.md` — how birthright vs requestable is decided
- `docs/RBAC-VS-ABAC.md` — model trade-offs

## Pre-commit checklist

- [ ] `out/` is regenerable and gitignored — don't commit the DB or generated reports
      unless you want the sample outputs in version control (I keep a copy in docs/sample-output)
- [ ] Data is synthetic (`bayline.example`) — no real identities
