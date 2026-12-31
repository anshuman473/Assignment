"""Loads the three feeds into SQLite. Safe to run any number of times."""
import csv, hashlib, json, sqlite3
from datetime import datetime
from decimal import Decimal, InvalidOperation

FORMATS = ["%Y-%m-%d %H:%M", "%d/%m/%Y %H:%M", "%d-%b-%Y %H:%M", "%Y-%m-%dT%H:%M:%SZ"]
FX_TO_USD = {"USD": Decimal("1"), "INR": Decimal("1") / Decimal("85")}   # fixed, stated rate
STATUSES = {"PickedUp", "InTransit", "Delayed", "OutForDelivery", "Delivered"}

def date(text):
    for f in FORMATS:                      # slashes are read as day/month/year
        try: return datetime.strptime(text.strip(), f).isoformat()
        except ValueError: pass
    raise ValueError(f"unreadable date: {text!r}")

def cents(text, currency="USD"):
    if currency not in FX_TO_USD: raise ValueError(f"unknown currency: {currency!r}")
    try: return int(round(Decimal(text) * FX_TO_USD[currency] * 100))
    except (InvalidOperation, OverflowError): raise ValueError(f"unreadable amount: {text!r}")

def need(row, key):
    value = str(row.get(key) or "").strip()
    if not value: raise ValueError(f"missing {key}")
    return value

def order(r):
    return (need(r, "order_id"), date(need(r, "order_date")), date(need(r, "promised_date")),
            cents(need(r, "value")), need(r, "tier"), r.get("carrier") or "UNKNOWN",
            cents(need(r, "contracted_rate")), need(r, "status"))

def event(r):
    if r.get("status") not in STATUSES: raise ValueError(f"unknown status: {r.get('status')!r}")
    return (need(r, "event_id"), need(r, "order_id"), r["status"], date(need(r, "timestamp")))

def invoice(r):
    return (need(r, "invoice_id"), need(r, "order_id"), need(r, "carrier"),
            cents(need(r, "amount"), need(r, "currency")), date(need(r, "invoice_date")))

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders(order_id TEXT PRIMARY KEY, order_date TEXT, promised_date TEXT,
  value_cents INT, tier TEXT, carrier TEXT, rate_cents INT, status TEXT);
CREATE TABLE IF NOT EXISTS events(event_id TEXT PRIMARY KEY, order_id TEXT, status TEXT, ts TEXT);
CREATE TABLE IF NOT EXISTS invoices(invoice_id TEXT PRIMARY KEY, order_id TEXT, carrier TEXT,
  amount_cents INT, invoice_date TEXT);
CREATE TABLE IF NOT EXISTS quarantine(row_hash TEXT PRIMARY KEY, source TEXT, raw TEXT, reason TEXT);
"""

def quarantine(db, source, raw, reason):
    key = hashlib.sha256((source + raw).encode()).hexdigest()
    db.execute("INSERT OR IGNORE INTO quarantine VALUES (?,?,?,?)", (key, source, raw, reason))

def load(db, table, rows, parse):
    for r in rows:
        raw = json.dumps(r, sort_keys=True)
        try:
            values = parse(r)
        except (ValueError, TypeError, AttributeError) as e:
            quarantine(db, table, raw, str(e)); continue
        id_col = db.execute(f"PRAGMA table_info({table})").fetchone()[1]
        old = db.execute(f"SELECT * FROM {table} WHERE {id_col}=?", (values[0],)).fetchone()
        if old is None:
            db.execute(f"INSERT INTO {table} VALUES ({','.join('?' * len(values))})", values)
        elif old != values:
            quarantine(db, table, raw, "same ID, different content")
        # else: exact repeat, nothing to do

def main(db_path="swiftship.db"):
    db = sqlite3.connect(db_path)
    db.executescript(SCHEMA)
    with db:  # one transaction: all or nothing
        load(db, "orders", csv.DictReader(open("data/erp.csv")), order)
        load(db, "events", json.load(open("data/tracking.json")), event)
        load(db, "invoices", csv.DictReader(open("data/invoices.csv")), invoice)
    for t in ["orders", "events", "invoices", "quarantine"]:
        print(t, db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
    for row in db.execute("SELECT source, reason FROM quarantine"): print("  ", *row)

if __name__ == "__main__":
    main()
