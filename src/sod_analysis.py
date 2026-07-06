#!/usr/bin/env python3
"""
Segregation-of-Duties (SoD) analysis over the entitlement dump.

Defines five toxic combinations - pairs of entitlements that let one person both
create and approve, or perform and conceal - and finds every user who holds both
sides. These are the findings that stop audits and enable fraud, so this is the
report an IAM analyst is most often asked to produce.

Outputs (out/):
  sod_matrix.md          - the toxic-combination matrix + rationale
  sod_violations.json    - every violator, which rule, which entitlements
  sod_violations.csv     - same, spreadsheet form for the GRC team

Run: python3 src/sod_analysis.py
"""
import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Five toxic combinations. (rule, tagA, tagB, business_risk)
SOD_RULES = [
    ("SoD-1 AP vendor fraud", "SOD-AP-CREATE", "SOD-AP-APPROVE",
     "Create a fictitious vendor and approve payments to it - classic disbursement fraud."),
    ("SoD-2 Journal concealment", "SOD-GL-POST", "SOD-GL-APPROVE",
     "Post a fraudulent journal entry and approve it yourself - hides the theft in the books."),
    ("SoD-3 Payroll manipulation", "SOD-PAY-EDIT", "SOD-PAY-APPROVE",
     "Add a ghost employee or change pay rates, then approve the payroll run."),
    ("SoD-4 Self-certification", "SOD-PROVISION", "SOD-CERTIFY",
     "Grant access, then certify your own grant as appropriate - defeats access review."),
    ("SoD-5 Change control bypass", "SOD-DEPLOY", "SOD-CHANGE-APPROVE",
     "Approve your own change ticket and push it to production - no independent review."),
]


def main():
    with open(ROOT / "data" / "entitlement_catalog.csv") as f:
        catalog = {r["entitlement_id"]: r for r in csv.DictReader(f)}
    tag_to_ents = defaultdict(list)
    for eid, r in catalog.items():
        if r["sod_tag"]:
            tag_to_ents[r["sod_tag"]].append(eid)

    with open(ROOT / "data" / "entitlement_assignments.csv") as f:
        assignments = list(csv.DictReader(f))
    with open(ROOT / "data" / "hr_feed_day0.csv") as f:
        users = {r["employee_id"]: r for r in csv.DictReader(f)}

    holder_tags = defaultdict(set)   # emp -> set(sod_tag)
    holder_ents = defaultdict(set)   # emp -> set(entitlement_id)
    for a in assignments:
        holder_ents[a["employee_id"]].add(a["entitlement_id"])
        tag = catalog[a["entitlement_id"]]["sod_tag"]
        if tag:
            holder_tags[a["employee_id"]].add(tag)

    violations = []
    for emp, tags in holder_tags.items():
        u = users[emp]
        for rule, a, b, risk in SOD_RULES:
            if a in tags and b in tags:
                held_a = [catalog[e]["entitlement_name"] for e in holder_ents[emp]
                          if catalog[e]["sod_tag"] == a]
                held_b = [catalog[e]["entitlement_name"] for e in holder_ents[emp]
                          if catalog[e]["sod_tag"] == b]
                violations.append({
                    "employee_id": emp, "upn": u["user_principal_name"],
                    "display_name": u["display_name"], "department": u["department"],
                    "job_title": u["job_title"], "rule": rule,
                    "risk": risk,
                    "entitlements": held_a + held_b,
                })
    violations.sort(key=lambda v: (v["rule"], v["employee_id"]))

    (ROOT / "out").mkdir(exist_ok=True)
    with open(ROOT / "out" / "sod_violations.json", "w") as f:
        json.dump({"rules": [{"rule": r, "tag_a": a, "tag_b": b, "risk": risk}
                             for r, a, b, risk in SOD_RULES],
                   "violation_count": len(violations),
                   "violations": violations}, f, indent=2)
    with open(ROOT / "out" / "sod_violations.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["employee_id", "upn", "department", "job_title", "rule", "entitlements"])
        for v in violations:
            w.writerow([v["employee_id"], v["upn"], v["department"], v["job_title"],
                        v["rule"], "; ".join(v["entitlements"])])

    # matrix doc
    by_rule = defaultdict(list)
    for v in violations:
        by_rule[v["rule"]].append(v)
    lines = [
        "# Segregation-of-Duties Matrix",
        "",
        "Five toxic combinations defined for Bayline. A user holding BOTH sides of any "
        "row can commit the fraud in the risk column without a second person. These are "
        "the SoD conflicts our access certifications and role design must prevent.",
        "",
        "| # | Toxic combination | Left entitlement class | Right entitlement class | Business risk |",
        "|---|---|---|---|---|",
    ]
    for i, (rule, a, b, risk) in enumerate(SOD_RULES, 1):
        an = ", ".join(catalog[e]["entitlement_name"] for e in tag_to_ents[a])
        bn = ", ".join(catalog[e]["entitlement_name"] for e in tag_to_ents[b])
        lines.append(f"| {i} | {rule.split(' ',1)[1]} | {an} | {bn} | {risk} |")
    lines += ["", f"## Current violations: {len(violations)}", ""]
    for rule, a, b, risk in SOD_RULES:
        vs = by_rule.get(rule, [])
        lines.append(f"**{rule}** — {len(vs)} violator(s)")
        for v in vs:
            lines.append(f"- {v['display_name']} ({v['upn']}), {v['job_title']}, "
                         f"{v['department']}: {', '.join(v['entitlements'])}")
        lines.append("")
    lines += ["## Remediation guidance", "",
              "For each violation the analyst chooses: remove one side of the conflict "
              "(preferred), or - if the business genuinely needs both - document a "
              "compensating control (independent monitoring, dual-approval, transaction "
              "review) and a risk acceptance with an owner and expiry. A permanent, "
              "undocumented SoD violation is an audit finding waiting to happen.",
              "",
              "Payroll Managers appear here by design: at this org the Payroll Manager "
              "role carries both edit and approve, which is *exactly* the kind of "
              "role-level SoD baked into a title that role engineering is supposed to "
              "catch and split."]
    (ROOT / "out" / "sod_matrix.md").write_text("\n".join(lines) + "\n")

    print(f"SoD rules={len(SOD_RULES)} | violations={len(violations)} | "
          f"violators={len(set(v['employee_id'] for v in violations))}")


if __name__ == "__main__":
    main()
