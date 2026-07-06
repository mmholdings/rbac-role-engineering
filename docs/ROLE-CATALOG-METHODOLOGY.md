# Role Catalog: Birthright vs Requestable

## What the catalog is

The mined role catalog (`out/role_catalog.json`) splits access into two tiers, and the
split is the whole governance point:

**Birthright** — access that comes automatically with the role, granted at hire and
recalculated on a move. In the catalog these are the entitlements a high fraction (≥60%
by default) of a role's members hold. If almost everyone with the job has it, it's part
of the job. Birthright is provisioned by automation (my JML engine) with no ticket.

**Requestable** — access some members of a role legitimately need but not all. It's not
part of the job, so it goes through an access request with approval, and it's the first
thing an access review scrutinizes. In the data these show up as the lower-prevalence
grants that *didn't* clear the birthright threshold.

## Why 60%, and why the threshold is a policy knob

The prevalence threshold is a dial between two failure modes. Set it too low (say 30%)
and you bless over-provisioning as birthright — the access half the team accumulated by
drift becomes official, and you've laundered the problem instead of fixing it. Set it
too high (95%) and almost nothing qualifies as birthright, so everything routes through
access requests and you've built bureaucracy without roles.

60% is a defensible starting point, not a law. `role_mining.py --threshold 0.7` re-runs
the whole analysis at a stricter bar; part of role engineering is running it at several
thresholds and letting the business owner see the trade. The output tells you the
member count and prevalence per entitlement so the owner can make an informed call —
"82% of AP Specialists hold NETSUITE_AP_CLERK, make it birthright; only 40% hold
Concur approval, keep it requestable."

## What "mining" actually did here

Against the 250-user / 2,433-assignment synthetic dump the miner produced 55 candidate
roles and modeled a **~62% reduction in directly-managed assignments** — most grants
collapse into one role assignment per user, leaving only the genuine exceptions as
direct. It separately surfaced 26 high-risk grants that fall outside any role: those
aren't role birthright, they're the over-provisioning and privileged-access outliers a
review needs to look at by hand.

## The honest caveats

Mined roles are *candidates*, never final. The algorithm finds what people *have*, which
includes what they have *wrongly* — the drift and the toxic access are in the input, so
they'll influence the output unless you subtract them. That's why the SoD analysis runs
alongside: a mined role that bundles two sides of a toxic pair (the Payroll Manager role
here carries both payroll edit and approve) must be split, not blessed. Real role
engineering is this loop — mine, review with the business owner, subtract the bad,
ratify, then govern the ratified catalog through certification. The code gets you the
defensible first draft in an afternoon instead of a quarter; the judgment is still human.
