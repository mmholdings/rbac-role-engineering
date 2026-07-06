# Segregation-of-Duties Matrix

Five toxic combinations defined for Bayline. A user holding BOTH sides of any row can commit the fraud in the risk column without a second person. These are the SoD conflicts our access certifications and role design must prevent.

| # | Toxic combination | Left entitlement class | Right entitlement class | Business risk |
|---|---|---|---|---|
| 1 | AP vendor fraud | NETSUITE_AP_CLERK | NETSUITE_AP_APPROVER | Create a fictitious vendor and approve payments to it - classic disbursement fraud. |
| 2 | Journal concealment | NETSUITE_GL_POST | NETSUITE_GL_APPROVE | Post a fraudulent journal entry and approve it yourself - hides the theft in the books. |
| 3 | Payroll manipulation | ADP_PAYROLL_EDIT | ADP_PAYROLL_APPROVE | Add a ghost employee or change pay rates, then approve the payroll run. |
| 4 | Self-certification | ENTRA_USER_ADMIN | IGA_CERT_ADMIN | Grant access, then certify your own grant as appropriate - defeats access review. |
| 5 | Change control bypass | GITHUB_PROD_DEPLOY | SNOW_CHANGE_APPROVER | Approve your own change ticket and push it to production - no independent review. |

## Current violations: 14

**SoD-1 AP vendor fraud** — 2 violator(s)
- Diane Reed (dreed@bayline.example), Accounts Payable Specialist, Finance: NETSUITE_AP_CLERK, NETSUITE_AP_APPROVER
- Emily Sanchez (esanchez@bayline.example), Financial Analyst, Finance: NETSUITE_AP_CLERK, NETSUITE_AP_APPROVER

**SoD-2 Journal concealment** — 1 violator(s)
- Robert Myers (rmyers@bayline.example), Financial Analyst, Finance: NETSUITE_GL_POST, NETSUITE_GL_APPROVE

**SoD-3 Payroll manipulation** — 2 violator(s)
- Andrea Kelly (akelly@bayline.example), Payroll Manager, Finance: ADP_PAYROLL_EDIT, ADP_PAYROLL_APPROVE
- Dmitri Edwards (dedwards@bayline.example), HR Business Partner, Human Resources: ADP_PAYROLL_EDIT, ADP_PAYROLL_APPROVE

**SoD-4 Self-certification** — 3 violator(s)
- Marcus Sanders (msanders@bayline.example), IAM Analyst, Information Technology: ENTRA_USER_ADMIN, IGA_CERT_ADMIN
- Raj Ward (rward@bayline.example), IAM Analyst, Information Technology: ENTRA_USER_ADMIN, IGA_CERT_ADMIN
- Cheryl Morris (cmorris@bayline.example), Help Desk Technician, Information Technology: ENTRA_USER_ADMIN, IGA_CERT_ADMIN

**SoD-5 Change control bypass** — 6 violator(s)
- Sofia Harris (sharris@bayline.example), Engineering Manager, Engineering: GITHUB_PROD_DEPLOY, SNOW_CHANGE_APPROVER
- Brenda Rivera (brivera@bayline.example), Engineering Manager, Engineering: GITHUB_PROD_DEPLOY, SNOW_CHANGE_APPROVER
- Evelyn Miller (emiller@bayline.example), Engineering Manager, Engineering: GITHUB_PROD_DEPLOY, SNOW_CHANGE_APPROVER
- Damian Gonzalez (dgonzalez2@bayline.example), Engineering Manager, Engineering: GITHUB_PROD_DEPLOY, SNOW_CHANGE_APPROVER
- Karen Harris (kharris@bayline.example), Senior Software Engineer, Engineering: GITHUB_PROD_DEPLOY, SNOW_CHANGE_APPROVER
- William Young (wyoung@bayline.example), QA Engineer, Engineering: GITHUB_PROD_DEPLOY, SNOW_CHANGE_APPROVER

## Remediation guidance

For each violation the analyst chooses: remove one side of the conflict (preferred), or - if the business genuinely needs both - document a compensating control (independent monitoring, dual-approval, transaction review) and a risk acceptance with an owner and expiry. A permanent, undocumented SoD violation is an audit finding waiting to happen.

Payroll Managers appear here by design: at this org the Payroll Manager role carries both edit and approve, which is *exactly* the kind of role-level SoD baked into a title that role engineering is supposed to catch and split.
