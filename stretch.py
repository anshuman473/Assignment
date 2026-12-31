"""Stretch features: action buttons with audit log, quarantine replay, dirty feed."""
import json
from datetime import datetime, timezone
import streamlit as st
import ingest, reconcile

PARSERS = {"orders": ingest.order, "events": ingest.event, "invoices": ingest.invoice}
ALIASES = {"due_date": "promised_date"}   # known renamed columns

def log(db, ref, action):
    db.execute("CREATE TABLE IF NOT EXISTS audit_log(at_utc TEXT, ref TEXT, action TEXT)")
    db.execute("INSERT INTO audit_log VALUES (?,?,?)",
               (datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), ref, action))

def actions(db, oid):
    for col, name in zip(st.columns(3), ["Approve Dispute", "Mark Resolved", "Escalate"]):
        if col.button(name, key=name):
            with db: log(db, oid, name)
            st.success(f"{name} saved for {oid}")

def replay(db):
    st.subheader("Fix and replay a quarantined record")
    rows = db.execute("SELECT row_hash, source, raw, reason FROM quarantine").fetchall()
    if not rows:
        return st.info("Quarantine is empty")
    key, table, raw, reason = st.selectbox("Record", rows, format_func=lambda r: f"{r[1]}: {r[3]}")
    text = st.text_area("Edit, then replay", raw, key=key)
    if st.button("Replay record"):
        try:
            row = json.loads(text)
            values = PARSERS[table](row)
        except (ValueError, TypeError, AttributeError) as e:
            return st.error(f"Still not readable: {e}")
        with db:
            ingest.load(db, table, [row], PARSERS[table])
            id_col = db.execute(f"PRAGMA table_info({table})").fetchone()[1]
            saved = db.execute(f"SELECT * FROM {table} WHERE {id_col}=?", (values[0],)).fetchone()
            if tuple(saved) == values:
                db.execute("DELETE FROM quarantine WHERE row_hash=?", (key,))
                log(db, values[0], "Replayed")
        reconcile.main()
        st.rerun()

def dirty_feed(db):
    st.subheader("Simulate dirty feed")
    st.caption("Sends an ERP batch with a renamed column, a bad row, and a repeated webhook. "
               "Clicking twice adds nothing.")
    if st.button("Simulate dirty feed"):
        base = dict(order_date="01/12/2026 09:00", value="900", tier="Enterprise",
                    carrier="DHL", contracted_rate="55", status="Active")
        erp = [{**base, "order_id": "ORD101", "due_date": "05-Dec-2026 09:00"},
               {**base, "order_id": "ORD102", "due_date": "soon"}]
        erp = [{ALIASES.get(k, k): v for k, v in r.items()} for r in erp]
        event = dict(event_id="EV101-0", order_id="ORD101", status="PickedUp",
                     timestamp="2026-12-01T09:00:00Z")
        with db:
            ingest.load(db, "orders", erp, ingest.order)
            ingest.load(db, "events", [event, event], ingest.event)
        reconcile.main()
        st.rerun()

def render(db):
    replay(db)
    dirty_feed(db)
    st.subheader("Audit log")
    db.execute("CREATE TABLE IF NOT EXISTS audit_log(at_utc TEXT, ref TEXT, action TEXT)")
    st.dataframe([dict(zip(["Time (UTC)", "Record", "Action"], r)) for r in
                  db.execute("SELECT * FROM audit_log ORDER BY rowid DESC")])
