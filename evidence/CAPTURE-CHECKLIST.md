# Evidence Capture Checklist — RBAC Role Engineering

## Already committed (fully local — no live capture needed)

This repo is pure local analysis over synthetic data, so its evidence is complete
without any tenant:

- `local-runs/role-mining-and-sql.txt` / `.png` — the miner, SoD analyzer, and pure-SQL
  SoD query running end to end, with the 14 violations enumerated
- `docs/sample-output/role_mining_report.md` — generated role catalog + ~62% reduction metric
- `docs/sample-output/sod_matrix.md` — the toxic-combination matrix with named violators
- `docs/sample-output/overprovisioning.json` — machine-readable metrics + outlier grants

## Optional live enrichment (if a tenant is available)

The analysis stands alone, but if you've stood up the Entra tenant from the hybrid lab
you can make it concrete:

- [ ] `entra-group-membership.png` — an Entra security group's members, showing the
      real directory equivalent of a mined role (redact tenant ID / UPNs)
- [ ] `entra-access-review-scope.png` — if you have P2, an Access Review scoped to a
      group, tying the mined "requestable" tier to a live review
