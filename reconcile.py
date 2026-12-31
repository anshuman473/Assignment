"""Matches the three feeds with fixed rules. All money is in US cents."""
import sqlite3
from datetime import datetime, timedelta

AS_OF = datetime(2026, 12, 30)                     # fixed "today"
TOLERANCE = 100                                    # $1.00
PENALTY_PCT = {"Enterprise": 10, "Standard": 5}    # assumed SLA penalty, % of order value
ts = datetime.fromisoformat

def main(db_path="swiftship.db"):
    db = sqlite3.connect(db_path)
    db.row_factory = sqlite3.Row
    orders = {o["order_id"]: o for o in db.execute("SELECT * FROM orders")}
    events = {}
    for e in db.execute("SELECT * FROM events ORDER BY ts, event_id"):
        events.setdefault(e["order_id"], []).append(e)
    found = []

    def flag(kind, oid, ref, carrier, cents, detail):
        o = orders.get(oid)
        found.append((kind, oid, ref, o["carrier"] if o else carrier,
                      o["tier"] if o else "Unknown", cents, detail))

    for oid, o in orders.items():
        history = events.get(oid, [])
        done = [e for e in history if e["status"] == "Delivered"]
        if o["status"] == "Cancelled":
            if history:
                flag("Conflict", oid, oid, None, 0, "cancelled order has tracking events")
            continue
        promised = ts(o["promised_date"])
        end = ts(done[0]["ts"]) if done else AS_OF
        if end > promised:
            state = "delivered" if done else "still not delivered"
            flag("SLA breach", oid, oid, None,
                 (o["value_cents"] * PENALTY_PCT.get(o["tier"], 5) + 50) // 100,
                 f"promised {promised}, {state} at {end}")
        if done and history[-1]["status"] != "Delivered":
            flag("Conflict", oid, oid, None, 0, "tracking update after delivery")
        if history and not done and AS_OF - ts(history[-1]["ts"]) > timedelta(hours=48):
            flag("Stalled", oid, oid, None, o["value_cents"], f"last update {history[-1]['ts']}")

    billed = set()
    for i in db.execute("SELECT * FROM invoices ORDER BY invoice_date, invoice_id"):
        oid, ref, amount, carrier = i["order_id"], i["invoice_id"], i["amount_cents"], i["carrier"]
        o = orders.get(oid)
        if o is None:
            flag("Orphan", oid, ref, carrier, amount, "invoice for unknown order")
        elif o["status"] == "Cancelled":
            flag("Overcharge", oid, ref, carrier, amount, "bill for cancelled order")
        elif oid in billed:
            flag("Overcharge", oid, ref, carrier, amount, "second bill for same shipment")
        elif amount - o["rate_cents"] > TOLERANCE:
            flag("Overcharge", oid, ref, carrier, amount - o["rate_cents"],
                 f"invoiced {amount/100:.2f}, contracted {o['rate_cents']/100:.2f}")
        billed.add(oid)

    for oid, history in events.items():
        if oid not in orders:
            flag("Orphan", oid, history[0]["event_id"], "UNKNOWN", 0, "tracking for unknown order")

    with db:  # rebuilt from scratch, so reruns never duplicate
        db.execute("DROP TABLE IF EXISTS exceptions")
        db.execute("""CREATE TABLE exceptions(type TEXT, order_id TEXT, ref TEXT, carrier TEXT,
                      tier TEXT, impact_cents INT, detail TEXT)""")
        db.executemany("INSERT INTO exceptions VALUES (?,?,?,?,?,?,?)", found)

    def report(title, sql):
        print(f"\n{title}")
        for name, count, cents in db.execute(sql):
            print(f"  {name:<12} {count:>3}  ${cents/100:,.2f}")

    base = "SELECT {0}, COUNT(*), SUM(impact_cents) FROM exceptions {1} GROUP BY {0} ORDER BY 3 DESC"
    report("By type (Stalled = order value at risk, not yet lost)", base.format("type", ""))
    report("Losses by carrier", base.format("carrier", "WHERE type != 'Stalled'"))
    report("Top 3 fixes", base.format("type", "WHERE type != 'Stalled'") + " LIMIT 3")

if __name__ == "__main__":
    main()
