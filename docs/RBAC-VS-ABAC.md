# RBAC vs ABAC — and Where Each Breaks at Scale

## The short version

RBAC (Role-Based Access Control) grants access through roles: you're an "AP Specialist,"
the role carries a fixed bundle of entitlements, done. ABAC (Attribute-Based Access
Control) grants access through policies evaluated against attributes at access time:
"allow if department = Finance AND clearance >= 2 AND resource.owner = user.costcenter
AND time is business hours." RBAC is a noun; ABAC is a sentence.

Most real organizations run **RBAC as the backbone with ABAC at the edges** — roles for
the birthright 80%, attribute rules for the contextual exceptions. This project is a
role-mining exercise, so it's RBAC-first; below is where I'd reach for ABAC and where
each model falls over.

## Where RBAC breaks: role explosion

RBAC's failure mode is combinatorial. The moment access depends on more than job title —
location, project, clearance, data classification, tenure — you can't express it in one
role, so you make more roles. "AP Specialist" becomes "AP Specialist – US – SOX-scoped"
and "AP Specialist – EU – GDPR-scoped" and so on. At real enterprises this produces more
roles than users, which is worse than no roles at all, because now nobody understands
the role model and every access request spawns a new role nobody will ever clean up.
The mining in this repo fights that directly: group by the natural axis, keep only
high-prevalence entitlements as role birthright, and push the long tail to requestable
access rather than minting a bespoke role for it.

## Where ABAC breaks: you can't answer "who has access?"

ABAC's power is its curse. Because access is computed at request time from attributes
and policies, there's no stored list of "everyone who can approve payments" — you'd have
to evaluate every policy against every user to find out. That makes the two questions
auditors and access reviews live on — *who can do X, and why* — genuinely hard to
answer. ABAC policies also get complex fast, and a subtle interaction between two rules
can silently grant access nobody intended. RBAC, for all its rigidity, is legible: group
membership is a list you can read.

## How I actually decide

Use **RBAC** for stable, job-driven access — the birthright bundle that comes with a
role and rarely changes. It's reviewable, it maps cleanly to certifications, and
"remove the role" is a clean revocation. This is the 80%.

Use **ABAC** for context that RBAC can't express without exploding: "only during a
change window," "only for records in your own cost center," "step up to MFA if the
device is unmanaged" (that last one is ABAC — Conditional Access *is* attribute-based
policy). Reach for it when the alternative is a dozen near-duplicate roles.

The mature pattern is layered: RBAC assigns the coarse role, ABAC policies refine what
that role can do in context. Zero Trust conditional access is exactly this — role gets
you in the door, attributes (device health, location, risk) decide the rest.

## The honest trade

Neither model saves you from the actual hard part: deciding what access a job *should*
have and keeping that decision current as the org changes. RBAC makes that decision
explicit and reviewable but rigid; ABAC makes it flexible but opaque. Role mining (this
repo) is how you bootstrap a defensible RBAC baseline from messy reality; access
certification (my `access-certification-workflow` repo) is how you keep it honest after.
Pick RBAC as the load-bearing structure because "who has access and why" is a question
you will be asked constantly — and answer the exceptions with attributes.
