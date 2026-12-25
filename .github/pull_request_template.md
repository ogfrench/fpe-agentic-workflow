## Current coordination

- **Current state:** implemented / locally tested / CI green / host tested / deployed / released (only mark what is true)
- **Head revision / last reconciled with CI and review threads:**
- **Current PR writer / tracker owner / authorized scope:**
- **Next action and owner / dependency or waiting condition:**
- **Open blockers, required independent review and human authorization:**

## Outcome and scope

What behavior or deliverable changes, why, and what is explicitly out of scope?

## Execution checklist

Replace examples with specific outcomes and acceptance criteria. Update in place;
replace stale status, link retained proof and leave blocked or unrun items open.

- [ ] Implement the scoped outcome and inspect the changed behavior
- [ ] Cover relevant regression, negative paths and security/privacy risks
- [ ] Run appropriate source, test and runtime checks; attach evidence
- [ ] Reconcile product-map and documentation impact, or explain why unchanged
- [ ] Resolve or explicitly account for review feedback and remaining blockers

## Risk and DUNE impact

- **Risk and sensitive paths:**
- **Affected capability and canonical owning implementation:**
- **Changed behavior, negative path and relevant executable boundary:**
- **Product Passport impact:** updated paths / unchanged with reason / blocked

## Evidence

- **Executed checks, environment, exact revision and results:**
- **Failed, blocked or not run:**
- **Host / UI / rollout evidence or limitations:**
- **Historical proof and decisions (links, if relevant):**

## Handover (when changing writers)

- **Writer stopped / transfer accepted:**
- **Authorized scope / stop condition:**
- **Recovery trigger, known-good revision/artifact and recovery owner (if consequential):**

## Repository checks

- [ ] Opened from a branch, not pushed to `main`
- [ ] `node scripts/check-public.mjs` passes
- [ ] `node --test` passes; generated files rebuilt with `node scripts/build-kb.mjs` when needed
- [ ] `claude plugin validate . --strict` passes (or explain unavailable host)
- [ ] I read the diff for client, project, private repository names and sensitive material (automated checks cannot detect everything)

Do not tick checks that were not performed. Leave them open and document the blocker.
