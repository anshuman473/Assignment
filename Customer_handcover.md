SwiftShip Logistics. Operations Handover Pack
Prepared for: VP of Operations, SwiftShip Logistics

Scope:ERP Orders, Carrier Tracking Webhooks and Billing Ledger Reconciliation

1. Where the Money Is Going

I see SwiftShip Logistics loses about $18,000/month to SLA penalties, billing disputes and manual spreadsheet work. In our reconciliation run, we found about $20,722.20 in risk across four problem types

- Billing overcharges: invoices, cancelled shipment bills and charges above contracted tolerance

- SLA breaches: Late or still-undelivered shipments, especially for Enterprise accounts first

- Stalled shipments: No tracking movement for over 48 hours while marked in transit
- Orphans & conflicts: Unmatched IDs or contradictory carrier and invoice statuses

3 Highest-Value Fixes (Ranked by Code-Calculated Impact):

1. Late deliveries, $3,573.90

2. Overcharges, $515.00

3. Unknown-order bills, $40.00

2. What Works Today vs. Weeks 2–4

- Live on Day 1: Safe batch ingestion ( re-runs), quarantine log with exact failure reasons, side‑by‑side exception viewer and pre‑checked carrier dispute and customer update drafts

- Needs IT / ERP Access (Weeks 2–4): Direct ERP export schema lock (preventing renamed columns), automated carrier webhook retries and authentication and ERP and finance approval hooks so disputes do not rely on copy‑paste

3. Operations Runbook

- If a carrier feed goes down:

1. Confirm ingestion lag on the dashboard and flag affected lanes as Feed Delayed

2. Pull the carriers CSV or export if downtime exceeds two hours; re‑run ingestion.

3. Notify Enterprise CS leads if any high‑value delivery window is within twelve hours.

- If quarantined records spike:

1. Filter quarantine by failure reason, such as missing carrier code, bad date or currency or orphan ID.

2. Route. Mapping faults to IT; route rate or ID mismatches to Billing Ops.

3. Fix and replay corrected records; verify they clear from quarantine without creating duplicate invoices

4. 30-Day KPIs (How We Prove Money Is Coming Back)

- Recovered / Dissatisfied Dollars: least 70% of confirmed overcharges formally disputed within five business days.

- Enterprise SLA Breach Rate: Measurable drop compared to baseline week.

- Quarantine Turnaround: than 24 hours median time to resolve or upscale.

- Manual Reconciliation Hours: Cut spreadsheet matching time by more than fifty percent
