# Brokerage deal tool: version 1 spec

Status: draft from the interview of 2026-12-09. Owner: Marlon. Open items are listed at the end.

## What it is

An internal deal pipeline for Marlon's Illinois brokerage, Chicago first. Independent agents who work under the brokerage use it to track their open deals, their stages, their key dates, and the split on each closed deal. The managing broker sees every deal and approves the stages that matter.

This is built inside the 25x125 repo. It reuses the deal pipeline, parcel lookup, feasibility engine, and map that already exist there. It is not a new product.

## Users and access

| Role | Sees | Can do |
| --- | --- | --- |
| Agent | Own deals, and deals shared with them | Create deals, move stages, edit dates and notes, share a deal with another agent |
| Managing broker | Every deal in the brokerage | Everything an agent can do, plus approve stage changes to Under contract and Closed |

- Sharing: two agents on one deal see the same record. Both can edit it.
- Approval: a move to Under contract or Closed by an agent waits for the broker's approval. The deal shows "pending approval" until then.
- Every access and approval is written to the audit log (existing `audit_log` table).

## Deal types and stage paths

Each deal has one type. The type sets the stage path.

**Listing side (seller):** Lead, Listed, Showing, Offer, Under contract, Inspection, Closed.

**Buyer side and investment/land:** stage paths not yet defined. Open item.

Any stage can move to Dead (lost or withdrawn), and Dead records a reason. Closed and Dead deals stay readable but cannot be edited without the broker.

## Version 1 scope, in build order

1. **Deals and stages.** Create, edit, move through the listing-side path, notes, next step, and the outreach log that already exists. Access and approval rules above.
2. **Splits.** Each closed deal calculates gross, brokerage share, and each agent's payout. Split models supported in v1:
   - Flat percentage per agent
   - Tiered by volume or count (thresholds per agent, numbers not yet set)
   - Capped desk fee (fee per deal until a yearly cap)
   - Per-deal transaction fee charged by the brokerage
   Each deal stores the split model and its inputs, so a later change to a rule does not change old results.
3. **Dates and deadlines.** Contingency, inspection, appraisal, and closing dates. Reminders before each one.
4. **Broker dashboard.** One screen listing every open deal with its stage, agent, next date, and any pending approval.
5. **CSV import and export.** Deals in and out, using the existing CSV format.

Kept from the repo, not changed in v1: parcel lookup, feasibility engine, map and lot scoring. They stay available; they are not part of the deal flow.

## Planned, not in v1

- MLS lookup of one listing and storage of its fields (allowed under the MRED rules once the license is confirmed)
- MLS data shown to other agents, and automatic sync of all listings (restricted; check the MRED license first)
- Capturing deals and dates from email and calendar
- Buyer-side and investment stage paths, once defined
- Tiered split rules beyond the v1 models above

## MLS rules that apply

The rules in `CLAUDE.md` apply in full. In short: no AI training or caching of MLS data, attribution on every MLS figure, honor seller opt-outs, never filter or rank listings by broker, and broker-only fields never reach agents outside the broker's view. The license itself is still to be checked before any MLS feature is built.

## Data rules that apply

- Every number shows its source and date. Split results show their inputs.
- Rules live in data files, not code. Split models and their thresholds go in `data/rules/`.
- Costs and margins follow the existing rules in `CLAUDE.md`.

## Done for v1

Week one is complete when all of these hold:
- An agent creates a deal, moves it through the listing-side path, and sets its dates.
- A move to Under contract or Closed waits for broker approval and is written to the audit log.
- The broker sees every deal on the dashboard.
- A closed deal shows its split under each of the four models.
- CSV import and export round-trip a sample of deals.

Each item is checked three ways before it is reported done: a test run, a query of the stored rows, and a screen check in the app.

## Open items

1. Tiered split thresholds and percentages for each agent (numbers needed).
2. Buyer-side and investment stage paths.
3. MRED license terms for sharing and sync. Not checked yet.
4. Whether brokerage fees come from the gross or the net of closing costs.
5. Which of the four split models each agent uses. Not yet recorded per agent.
