"""Writes ROOT_CAUSES.md and EMAILS.md from the database, so IDs and amounts always match."""
import sqlite3
import ingest, reconcile

ingest.main(); reconcile.main()
db = sqlite3.connect("swiftship.db"); db.row_factory = sqlite3.Row
all_ = lambda sql, *p: db.execute(sql, p).fetchall()
usd = lambda c: f"USD {c/100:,.2f}"
when = lambda s: s.replace("T", " ")[:16]

out = ["# Root causes: the largest case in each of the top 3 loss types\n"]
for kind in ["SLA breach", "Overcharge", "Orphan"]:
    x = all_("SELECT * FROM exceptions WHERE type=? ORDER BY impact_cents DESC, ref LIMIT 1", kind)[0]
    oid = x["order_id"]
    order = all_("SELECT * FROM orders WHERE order_id=?", oid)
    out.append(f"## {kind}: {oid} ({usd(x['impact_cents'])})\n")
    if order:
        o = order[0]
        out.append(f"- Ordered {when(o['order_date'])}, promised {when(o['promised_date'])}. {o['tier']}, {o['carrier']}.")
    else:
        out.append("- There is no ERP order with this ID, so there is no contracted amount to compare.")
    for e in all_("SELECT * FROM events WHERE order_id=? ORDER BY ts", oid):
        out.append(f"- {e['status']}: {when(e['ts'])}")
    for i in all_("SELECT * FROM invoices WHERE order_id=?", oid):
        rate = f", contracted {usd(order[0]['rate_cents'])}" if order else ""
        out.append(f"- Invoice {i['invoice_id']} ({when(i['invoice_date'])}): invoiced {usd(i['amount_cents'])}{rate}.")
    cause = {"SLA breach": "The shipment was not delivered by the promised time. The data does not show why; ask the carrier. The penalty is our assumed rate.",
             "Overcharge": f"The invoice was not checked against the order before payment review: {x['detail']}.",
             "Orphan": "The carrier billed an order ID that is not in the ERP. Either the ID is wrong or the order is missing."}[kind]
    if x["detail"] == "bill for cancelled order" and all_("SELECT 1 FROM events WHERE order_id=? AND status='Delivered'", oid):
        cause = "The ERP says cancelled, but tracking says delivered. Confirm which is right before disputing this bill."
    out.append(f"\n**Cause:** {cause}\n")
open("ROOT_CAUSES.md", "w").write("\n".join(out))

HELD = """(e.detail = 'bill for cancelled order' AND e.order_id IN
          (SELECT order_id FROM events WHERE status='Delivered'))"""
top = all_(f"""SELECT i.carrier, SUM(e.impact_cents) total FROM exceptions e JOIN invoices i ON i.invoice_id=e.ref
              WHERE e.type='Overcharge' AND NOT {HELD} GROUP BY i.carrier ORDER BY total DESC LIMIT 1""")[0]
lines = all_(f"""SELECT e.*, i.amount_cents billed FROM exceptions e JOIN invoices i ON i.invoice_id=e.ref
                WHERE e.type='Overcharge' AND NOT {HELD} AND i.carrier=? ORDER BY e.ref""", top["carrier"])
items = "\n".join(f"- {r['ref']} (order {r['order_id']}): billed {usd(r['billed'])}, disputed {usd(r['impact_cents'])}. Reason: {r['detail']}." for r in lines)
late = all_("""SELECT o.*, e.detail FROM exceptions e JOIN orders o USING(order_id)
               WHERE e.type='SLA breach' ORDER BY e.impact_cents DESC, o.order_id LIMIT 1""")[0]
done = all_("SELECT ts FROM events WHERE order_id=? AND status='Delivered' ORDER BY ts", late["order_id"])
status = f"It was delivered on {when(done[0]['ts'])}." if done else "Our records do not yet show it as delivered. We will send you an update within one business day."
open("EMAILS.md", "w").write(f"""# 1. Carrier dispute notice

**Subject:** Billing dispute: {len(lines)} invoices, {usd(top['total'])}

Hello {top['carrier']} billing team,

We are disputing the following charges:

{items}

Total disputed: {usd(top['total'])}. Non-USD invoices are converted at USD 1 = INR 85.

Please send a credit note, or evidence supporting these charges, within 7 days.

Regards,
SwiftShip Logistics Operations

# 2. Customer update

**Subject:** Update on your order {late['order_id']}

Hello,

Your order {late['order_id']} was promised for {when(late['promised_date'])}. We missed that date, and we are sorry.

{status}

Please reply to this email if you have any questions.

Regards,
SwiftShip Logistics Operations
""")
