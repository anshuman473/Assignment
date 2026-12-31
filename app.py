import os, sqlite3
import pandas as pd
import streamlit as st
import ingest, reconcile, stretch

os.chdir(os.path.dirname(os.path.abspath(__file__)))
st.set_page_config(page_title="SwiftShip: where the money goes", layout="wide")

@st.cache_resource
def build():
    if not os.path.exists("data/erp.csv"):
        import generate_data  # creates the data folder and files
    ingest.main()
    reconcile.main()

build()
db = sqlite3.connect("swiftship.db")
q = lambda sql, *p: pd.read_sql(sql, db, params=p)
ex = q("SELECT * FROM exceptions")

st.title("SwiftShip: where the money is going")
st.caption(f"As of {reconcile.AS_OF:%d %b %Y}. All amounts in USD.")
cols = st.columns(3)
for col, label, field in zip(cols, ["Carrier", "Tier", "Exception type"], ["carrier", "tier", "type"]):
    picked = col.multiselect(label, sorted(ex[field].unique()), key=label)
    if picked:
        ex = ex[ex[field].isin(picked)]

# A stalled order counts its full value once, so its SLA penalty is not added again.
stalled = set(ex[ex.type == "Stalled"].order_id)
counted = ex[~((ex.type == "SLA breach") & ex.order_id.isin(stalled))]
active = q("SELECT order_id, carrier, tier FROM orders WHERE status != 'Cancelled'")
breaches = q("SELECT * FROM exceptions WHERE type = 'SLA breach'")
for field, label in [("carrier", "Carrier"), ("tier", "Tier")]:  # ignores the type filter
    picked = st.session_state.get(label)
    if picked:
        active = active[active[field].isin(picked)]
        breaches = breaches[breaches[field].isin(picked)]
late = breaches.order_id.nunique()

k = st.columns(4)
k[0].metric("Total $ at risk", f"${counted.impact_cents.sum()/100:,.2f}")
k[1].metric("SLA breach rate", f"{late/max(len(active),1):.1%}")
over = ex[ex.type == "Overcharge"]
k[2].metric("Overcharges found", f"{len(over)} (${over.impact_cents.sum()/100:,.2f})")
k[3].metric("Quarantined records", int(q("SELECT COUNT(*) n FROM quarantine").n[0]))

left, right = st.columns(2)
for col, field in [(left, "type"), (right, "carrier")]:
    col.subheader(f"$ at risk by {field}")
    col.bar_chart(counted.groupby(field).impact_cents.sum() / 100)

st.subheader("Exceptions (tick a row to see its records)")
view = ex.sort_values("impact_cents", ascending=False).reset_index(drop=True)
shown = view.assign(impact_usd=view.impact_cents / 100).drop(columns="impact_cents")
pick = st.dataframe(shown, hide_index=True, use_container_width=True,
                    on_select="rerun", selection_mode="single-row")

if pick.selection.rows:
    oid = view.iloc[pick.selection.rows[0]].order_id
    for col, title, table in zip(st.columns(3), ["ERP order", "Tracking", "Invoices"],
                                 ["orders", "events", "invoices"]):
        col.markdown(f"**{title}: {oid}**")
        order_by = " ORDER BY ts" if table == "events" else ""
        rows = q(f"SELECT * FROM {table} WHERE order_id=?" + order_by, oid)
        for name in [c for c in rows.columns if c.endswith("_cents")]:
            rows[name.replace("_cents", "_usd")] = rows.pop(name) / 100
        if rows.empty: col.info("No record")
        elif table == "orders": col.dataframe(rows.T.astype(str), use_container_width=True)
        else: col.dataframe(rows, hide_index=True, use_container_width=True)

    stretch.actions(db, oid)

with st.expander("Quarantined records and reasons"):
    st.dataframe(q("SELECT source, reason, raw FROM quarantine"), hide_index=True)

stretch.render(db)
