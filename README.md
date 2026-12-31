# SwiftShip reconciliation

Run: `pip install -r requirements.txt` then `streamlit run app.py`

## Assumed rules (not given in the brief)
- Today is fixed at 30 Dec 2026. All times share one time zone. 05/12 means 5 December.
- USD 1 = INR 85.
- SLA penalty: 10% of order value (Enterprise), 5% (Standard).
- Overcharge: more than USD 1 above the contracted rate. Second and cancelled-order bills count in full.
- Stalled: undelivered with no update for over 48 hours. Full order value is at risk.
- A stalled order's SLA penalty is not added again to the total.
