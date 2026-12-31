"""Creates messy seed data. A fixed seed gives the same files every run."""
import csv, json, os, random
from datetime import datetime, timedelta

random.seed(42)
os.makedirs("data", exist_ok=True)
START = datetime(2026, 12, 1, 9, 0)
FORMATS = ["%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M", "%d-%b-%Y %H:%M"]
messy = lambda d: d.strftime(random.choice(FORMATS))

orders, events, invoices = [], [], []
for i in range(1, 61):
    oid = f"ORD{i:03}"
    carrier = random.choice(["FEDX", "DHL", "BLUD"])
    placed = START + timedelta(days=random.randint(0, 20))
    promised = placed + timedelta(days=4)
    rate = random.choice([40, 55, 70])          # contracted freight rate, USD
    cancelled = i % 17 == 0
    orders.append(dict(order_id=oid, order_date=messy(placed), promised_date=messy(promised),
        value=random.randint(500, 5000), tier=random.choice(["Enterprise", "Standard"]),
        carrier="" if i % 13 == 0 else carrier, contracted_rate=rate,
        status="Cancelled" if cancelled else "Active"))

    steps = ["PickedUp", "InTransit", "OutForDelivery", "Delivered"]
    if i % 9 == 0: steps = steps[:2]            # goes silent: stalled
    late = 3 if i % 5 == 0 else 0               # days late
    for n, status in enumerate(steps):
        when = placed + timedelta(days=n + (late if status == "Delivered" else 0))
        events.append(dict(event_id=f"EV{i:03}-{n}", order_id=oid, status=status,
                           timestamp=when.strftime("%Y-%m-%dT%H:%M:%SZ")))

    amount = rate + (25 if i % 7 == 0 else 0)   # some overcharges
    currency = "INR" if i % 8 == 0 else "USD"
    if currency == "INR": amount *= 85
    inv = dict(invoice_id=f"INV{i:03}", order_id=oid, carrier=carrier,
               amount=f"{amount:.2f}", currency=currency, invoice_date=messy(promised))
    invoices.append(inv)
    if i % 19 == 0:                             # same shipment billed twice
        invoices.append({**inv, "invoice_id": f"INV{i:03}B"})

# Planted faults
orders += [orders[0], orders[1]]                                   # duplicate rows
orders.append({**orders[2], "order_id": "ORD900", "promised_date": "next Friday"})
events += events[:5]                                               # repeated webhooks
events.append(dict(event_id="EV-X1", order_id="ORD999", status="InTransit",
                   timestamp="2026-12-10T10:00:00Z"))              # orphan
events.append(dict(event_id="EV-X2", order_id="ORD004", status="Teleported",
                   timestamp="2026-12-10T10:00:00Z"))              # bad status
random.shuffle(events)                                             # out of order
invoices.append({**invoices[0], "invoice_id": "INV900", "order_id": "ORD888"})   # orphan
invoices.append({**invoices[1], "invoice_id": "INV901", "amount": "forty"})

def write_csv(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)

write_csv("data/erp.csv", orders)
write_csv("data/invoices.csv", invoices)
with open("data/tracking.json", "w") as f: json.dump(events, f, indent=1)
print(len(orders), "order rows,", len(events), "events,", len(invoices), "invoices")
