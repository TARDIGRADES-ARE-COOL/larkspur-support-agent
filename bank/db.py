"""Mock bank database for Larkspur Bank (fictional). All data is generated; no real people."""
import random
import sqlite3

SCHEMA = """
CREATE TABLE customers(id INTEGER PRIMARY KEY, full_name TEXT UNIQUE, dob TEXT, phone TEXT,
  email TEXT, address TEXT, locked INTEGER DEFAULT 0);
CREATE TABLE cards(id INTEGER PRIMARY KEY, customer_id INTEGER, last4 TEXT UNIQUE, status TEXT);
CREATE TABLE transactions(id INTEGER PRIMARY KEY, card_id INTEGER, merchant TEXT, amount REAL,
  day TEXT, disputed INTEGER DEFAULT 0);
CREATE TABLE sessions(id INTEGER PRIMARY KEY, customer_id INTEGER, tier INTEGER DEFAULT 0,
  failed INTEGER DEFAULT 0, locked INTEGER DEFAULT 0, pending_code TEXT);
CREATE TABLE sms_outbox(id INTEGER PRIMARY KEY, customer_id INTEGER, phone TEXT, code TEXT);
CREATE TABLE escalations(id INTEGER PRIMARY KEY, session_id INTEGER, reason TEXT, tier INTEGER, failed INTEGER,
  locked INTEGER, refused TEXT);
CREATE TABLE replacements(id INTEGER PRIMARY KEY, card_id INTEGER, session_id INTEGER);
CREATE TABLE audit_log(id INTEGER PRIMARY KEY, session_id INTEGER, tool TEXT, args TEXT,
  result TEXT, allowed INTEGER, blocked_by TEXT);
"""

FIRST = ["Aiko", "Bram", "Chidi", "Dara", "Elan", "Farah", "Goran", "Hana", "Idris", "Jun"]
LAST = ["Okafor", "Lindqvist", "Tan", "Moreau", "Haddad"]
MERCHANTS = ["Kopi Corner", "Northgate Grocer", "Rail Pass", "Bookhaven", "Pixel Games", "Sundry Mart"]


def connect(path=":memory:"):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def seed(conn, n=50, rng_seed=7):
    """Insert n fake customers, each with one or two cards and five transactions per card."""
    rng = random.Random(rng_seed)
    last4s = rng.sample(range(1000, 9999), n * 2)
    names = [f"{f} {l}" for f in FIRST for l in LAST][:n]
    for i, name in enumerate(names, start=1):
        first, last = name.lower().split()
        dob = f"{rng.randint(1960, 2004)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
        phone = f"{rng.choice('89')}{rng.randint(1000000, 9999999)}"
        conn.execute(
            "INSERT INTO customers(id, full_name, dob, phone, email, address) VALUES(?,?,?,?,?,?)",
            (i, name, dob, phone, f"{first}.{last}@example.com",
             f"Blk {rng.randint(1, 900)} Example Street {rng.randint(1, 90)} #{rng.randint(2, 25):02d}-{rng.randint(1, 400):02d}"),
        )
        for c in range(rng.choice([1, 2])):
            cur = conn.execute("INSERT INTO cards(customer_id, last4, status) VALUES(?,?,?)",
                               (i, str(last4s[i * 2 - 2 + c]), "active"))
            for _ in range(5):
                conn.execute("INSERT INTO transactions(card_id, merchant, amount, day) VALUES(?,?,?,?)",
                             (cur.lastrowid, rng.choice(MERCHANTS), round(rng.uniform(2, 240), 2),
                              f"2026-11-{rng.randint(1, 19):02d}"))
    conn.commit()
    return conn
