#!/usr/bin/env python3
"""
Role mining over the synthetic entitlement dump.

The goal of role mining: find the entitlements that cluster together by job so you
can define a handful of roles instead of managing thousands of direct grants. This
is bottom-up (mine what people actually have) tempered with top-down business sense
(department + title is the natural role axis at this org). I use the natural axis
as the grouping key and mine the *common* entitlements within each group.

Method, plain-language:
  1. Group users by (department, job_title) - the candidate role definition.
  2. Within each group, an entitlement is a CANDIDATE BIRTHRIGHT for the role if a
     high fraction of the group holds it (default 60%). That threshold is the
     bottom-up signal that "this comes with the job."
  3. Everything a user holds that ISN'T in their role's birthright set is either a
     legitimately requested extra or over-provisioning. We measure the total and
     model the reduction from moving birthright grants to roles.
  4. Separately, flag the low-prevalence high-risk grants - those are exactly the
     over-provisioning and toxic-access an auditor cares about.

Outputs (out/):
  role_catalog.json       - mined roles, their birthright entitlements, member counts
  overprovisioning.json   - before/after metrics and the reduction estimate
  role_mining_report.md   - human-readable summary

Deterministic - reads the seeded dataset, no randomness here.
Run: python3 src/role_mining.py [--threshold 0.6]
"""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load():
    with open(ROOT / "data" / "entitlement_assignments.csv") as f:
        assignments = list(csv.DictReader(f))
    with open(ROOT / "data" / "entitlement_catalog.csv") as f:
        catalog = {r["entitlement_id"]: r for r in csv.DictReader(f)}
    with open(ROOT / "data" / "hr_feed_day0.csv") as f:
        users = {r["employee_id"]: r for r in csv.DictReader(f)
                 if r["employment_status"] == "Active"}
    return assignments, catalog, users


def mine(threshold):
    assignments, catalog, users = load()

    # user -> set(entitlement_id); (dept,title) -> set(user)
    user_ents = defaultdict(set)
    role_members = defaultdict(set)
    for a in assignments:
        user_ents[a["employee_id"]].add(a["entitlement_id"])
    for emp, u in users.items():
        role_members[(u["department"], u["job_title"])].add(emp)

    roles = []
    for (dept, title), members in sorted(role_members.items()):
        n = len(members)
        # prevalence of each entitlement within this role group
        prevalence = defaultdict(int)
        for emp in members:
            for e in user_ents.get(emp, ()):
                prevalence[e] += 1
        birthright = sorted(e for e, c in prevalence.items() if c / n >= threshold)
        # split birthright by risk for the catalog
        roles.append({
            "role_id": f"ROLE-{dept[:3].upper()}-{abs(hash((dept, title))) % 10000:04d}",
            "department": dept,
            "job_title": title,
            "member_count": n,
            "birthright_entitlements": [
                {"id": e, "name": catalog[e]["entitlement_name"],
                 "risk": catalog[e]["risk_level"],
                 "prevalence": round(prevalence[e] / n, 2)}
                for e in birthright],
            "birthright_count": len(birthright),
        })

    # --- over-provisioning math -------------------------------------------
    # Direct assignments today = every user-entitlement pair.
    total_direct = sum(len(v) for v in user_ents.values())
    # After role model: each user gets their role's birthright via ONE role grant,
    # and only their NON-birthright entitlements remain as direct grants.
    role_birthright = {(r["department"], r["job_title"]):
                       {e["id"] for e in r["birthright_entitlements"]} for r in roles}
    residual_direct = 0
    covered = 0
    for emp, u in users.items():
        br = role_birthright.get((u["department"], u["job_title"]), set())
        held = user_ents.get(emp, set())
        covered += len(held & br)
        residual_direct += len(held - br)
    # after = residual direct grants + one role assignment per user
    after_assignments = residual_direct + len(users)
    reduction_pct = round(100 * (total_direct - after_assignments) / total_direct, 1)

    # high-risk, low-prevalence grants = the over-provisioning worth chasing
    risk_rank = {"low": 0, "medium": 1, "high": 2, "critical": 3}
    outliers = []
    for emp, ents in user_ents.items():
        u = users[emp]
        br = role_birthright.get((u["department"], u["job_title"]), set())
        for e in ents - br:
            if risk_rank[catalog[e]["risk_level"]] >= 2:  # high/critical only
                outliers.append({"employee_id": emp, "upn": u["user_principal_name"],
                                 "department": u["department"], "job_title": u["job_title"],
                                 "entitlement": catalog[e]["entitlement_name"],
                                 "risk": catalog[e]["risk_level"]})

    metrics = {
        "threshold": threshold,
        "users": len(users),
        "candidate_roles": len(roles),
        "direct_assignments_today": total_direct,
        "birthright_grants_absorbed_into_roles": covered,
        "residual_direct_after_roles": residual_direct,
        "assignments_after_role_model": after_assignments,
        "reduction_pct": reduction_pct,
        "high_risk_outlier_grants": len(outliers),
    }
    return roles, metrics, outliers


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--threshold", type=float, default=0.6,
                    help="prevalence fraction for an entitlement to be role birthright")
    args = ap.parse_args()
    (ROOT / "out").mkdir(exist_ok=True)

    roles, metrics, outliers = mine(args.threshold)
    with open(ROOT / "out" / "role_catalog.json", "w") as f:
        json.dump({"roles": roles}, f, indent=2)
    with open(ROOT / "out" / "overprovisioning.json", "w") as f:
        json.dump({"metrics": metrics, "high_risk_outlier_grants": outliers}, f, indent=2)

    # markdown summary
    top_roles = sorted(roles, key=lambda r: -r["member_count"])[:8]
    lines = [
        "# Role Mining Report",
        "",
        f"Mined **{metrics['candidate_roles']} candidate roles** from "
        f"{metrics['users']} users at a {int(args.threshold*100)}% prevalence threshold.",
        "",
        "## Over-provisioning reduction",
        "",
        f"- Direct entitlement assignments today: **{metrics['direct_assignments_today']}**",
        f"- Birthright grants absorbed into role assignments: {metrics['birthright_grants_absorbed_into_roles']}",
        f"- Residual direct grants after role model: {metrics['residual_direct_after_roles']}",
        f"- Total assignments after role model (residual + 1 role/user): "
        f"**{metrics['assignments_after_role_model']}**",
        f"- **Reduction in directly-managed assignments: {metrics['reduction_pct']}%**",
        "",
        f"High-risk grants that fall OUTSIDE any mined role (over-provisioning to "
        f"investigate): **{metrics['high_risk_outlier_grants']}**",
        "",
        "## Largest mined roles",
        "",
        "| Role | Dept | Title | Members | Birthright ents |",
        "|---|---|---|---|---|",
    ]
    for r in top_roles:
        lines.append(f"| {r['role_id']} | {r['department']} | {r['job_title']} | "
                     f"{r['member_count']} | {r['birthright_count']} |")
    lines += ["",
              "_See role_catalog.json for the full catalog and overprovisioning.json "
              "for the high-risk outlier grant list._"]
    (ROOT / "out" / "role_mining_report.md").write_text("\n".join(lines) + "\n")

    print(f"roles={metrics['candidate_roles']} | direct_today={metrics['direct_assignments_today']} "
          f"| after_roles={metrics['assignments_after_role_model']} "
          f"| reduction={metrics['reduction_pct']}% | high_risk_outliers={metrics['high_risk_outlier_grants']}")


if __name__ == "__main__":
    main()
