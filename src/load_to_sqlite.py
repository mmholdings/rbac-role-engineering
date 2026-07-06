#!/usr/bin/env python3
"""
Load the synthetic HR feed + entitlement dump into a SQLite database so the SQL
in sql/ can run against it. SQLite because it's zero-install, file-based, and the
queries are portable to any real SQL engine an org actually runs (the analytic
SQL is standard; only the CREATE TABLE types would change).

Produces out/iam.db with tables: users, entitlements, assignments, and a couple
of convenience views. Idempotent - drops and rebuilds.

Run: python3 src/load_to_sqlite.py
"""
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "out" / "iam.db"


def main():
    DB.parent.mkdir(exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    cur = con.cursor()

    cur.executescript("""
    CREATE TABLE users (
        employee_id   TEXT PRIMARY KEY,
        display_name  TEXT,
        upn           TEXT UNIQUE,
        department    TEXT,
        job_title     TEXT,
        manager_id    TEXT,
        location      TEXT,
        employee_type TEXT,
        status        TEXT
    );
    CREATE TABLE entitlements (
        entitlement_id   TEXT PRIMARY KEY,
        entitlement_name TEXT,
        source_app       TEXT,
        entitlement_type TEXT,
        risk_level       TEXT,
        sod_tag          TEXT,
        description      TEXT
    );
    CREATE TABLE assignments (
        employee_id      TEXT,
        upn              TEXT,
        department       TEXT,
        job_title        TEXT,
        entitlement_id   TEXT,
        entitlement_name TEXT,
        source_app       TEXT,
        entitlement_type TEXT,
        risk_level       TEXT,
        assignment_type  TEXT,
        assigned_date    TEXT,
        last_used_date   TEXT,
        assigned_by      TEXT,
        FOREIGN KEY (employee_id) REFERENCES users(employee_id),
        FOREIGN KEY (entitlement_id) REFERENCES entitlements(entitlement_id)
    );
    """)

    with open(ROOT / "data" / "hr_feed_day0.csv") as f:
        rows = [(r["employee_id"], r["display_name"], r["user_principal_name"],
                 r["department"], r["job_title"], r["manager_id"], r["location"],
                 r["employee_type"], r["employment_status"])
                for r in csv.DictReader(f)]
    cur.executemany("INSERT INTO users VALUES (?,?,?,?,?,?,?,?,?)", rows)

    with open(ROOT / "data" / "entitlement_catalog.csv") as f:
        rows = [(r["entitlement_id"], r["entitlement_name"], r["source_app"],
                 r["entitlement_type"], r["risk_level"], r["sod_tag"], r["description"])
                for r in csv.DictReader(f)]
    cur.executemany("INSERT INTO entitlements VALUES (?,?,?,?,?,?,?)", rows)

    with open(ROOT / "data" / "entitlement_assignments.csv") as f:
        rows = [(r["employee_id"], r["user_principal_name"], r["department"], r["job_title"],
                 r["entitlement_id"], r["entitlement_name"], r["source_app"],
                 r["entitlement_type"], r["risk_level"], r["assignment_type"],
                 r["assigned_date"], r["last_used_date"], r["assigned_by"])
                for r in csv.DictReader(f)]
    cur.executemany("INSERT INTO assignments VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)

    # convenience view: assignment count per user
    cur.executescript("""
    CREATE VIEW user_entitlement_counts AS
      SELECT u.employee_id, u.upn, u.department, u.job_title,
             COUNT(a.entitlement_id) AS entitlement_count
      FROM users u LEFT JOIN assignments a ON a.employee_id = u.employee_id
      GROUP BY u.employee_id;
    """)

    con.commit()
    n = lambda t: cur.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
    print(f"built {DB.name}: users={n('users')} entitlements={n('entitlements')} "
          f"assignments={n('assignments')}")
    con.close()


if __name__ == "__main__":
    main()
