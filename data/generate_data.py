"""
Synthetic AML Transaction Dataset Generator
Produces realistic suspicious and clean transaction patterns
"""
import sqlite3
import random
import uuid
from datetime import datetime, timedelta
import os
import math

COUNTRIES = ["US", "UK", "DE", "FR", "CH", "AE", "SG", "HK", "KY", "PA", "RU", "CN", "MX", "BR", "NG"]
HIGH_RISK_COUNTRIES = ["KY", "PA", "AE", "RU", "NG"]
BANKS = ["Chase", "BoA", "HSBC", "Deutsche", "UBS", "Standard Chartered", "First National", "CitiBank", "Wells Fargo"]
BUSINESS_TYPES = ["LLC", "Corp", "Ltd", "Inc", "Holdings", "Ventures", "Consulting", "Trading", "Investments"]
CURRENCIES = ["USD", "EUR", "GBP", "CHF", "SGD", "AED"]

# ── Noise helpers ─────────────────────────────────────────────────────────────

def _jitter_amount(base: float, pct: float = 0.08) -> float:
    """Apply ±pct gaussian-ish jitter so amounts don't look machine-round."""
    noise = random.gauss(0, base * pct)
    return round(max(1.0, base + noise), 2)

def _jitter_time(base_dt: datetime, max_minutes: int = 47) -> datetime:
    """Offset a timestamp by a random amount so intervals aren't uniform."""
    return base_dt + timedelta(minutes=random.randint(-max_minutes, max_minutes),
                               seconds=random.randint(0, 59))

def _noisy_memo() -> str:
    """Return a slightly varied memo string."""
    bases = [
        "Payment", "Invoice #{}", "Transfer ref {}", "Settlement {}",
        "Fees - {}", "Service {}",  "Ref {}", "Order #{}"
    ]
    template = random.choice(bases)
    ref = random.randint(1000, 99999)
    return template.format(ref) if "{}" in template else template

def _random_currency(primary: str = "USD") -> str:
    """Mostly primary currency with occasional FX noise."""
    return primary if random.random() < 0.82 else random.choice(CURRENCIES)

def random_account():
    return f"ACC{random.randint(100000, 999999)}"

def random_name(is_business=False):
    first = ["Alpha", "Beta", "Gamma", "Delta", "Omega", "Nexus", "Apex", "Prime", "Titan", "Atlas",
             "John", "Maria", "David", "Sarah", "Michael", "Lisa", "Robert", "Emma", "James", "Anna"]
    last = ["Smith", "Jones", "Williams", "Brown", "Taylor", "Davies", "Wilson", "Evans", "Thompson", "Walker"]
    if is_business:
        return f"{random.choice(first)} {random.choice(BUSINESS_TYPES)}"
    return f"{random.choice(first)} {random.choice(last)}"

def generate_transactions(db_path: str):
    conn = sqlite3.connect(db_path)
    c = conn.cursor()

    # Drop and recreate so every call produces a completely fresh dataset
    c.execute("DROP TABLE IF EXISTS transactions")
    c.execute("DROP TABLE IF EXISTS accounts")

    c.execute("""CREATE TABLE transactions (
        tx_id TEXT PRIMARY KEY,
        timestamp TEXT,
        sender_account TEXT,
        sender_name TEXT,
        receiver_account TEXT,
        receiver_name TEXT,
        amount REAL,
        currency TEXT,
        transaction_type TEXT,
        sender_country TEXT,
        receiver_country TEXT,
        bank TEXT,
        memo TEXT,
        flagged INTEGER DEFAULT 0,
        typology TEXT DEFAULT NULL
    )""")

    c.execute("""CREATE TABLE accounts (
        account_id TEXT PRIMARY KEY,
        account_name TEXT,
        account_type TEXT,
        country TEXT,
        risk_score REAL DEFAULT 0.0,
        created_at TEXT
    )""")
    conn.commit()

    base_time = datetime.now() - timedelta(days=90)
    txs = []
    accounts = {}

    def add_account(acc_id, name, acc_type, country):
        if acc_id not in accounts:
            accounts[acc_id] = (acc_id, name, acc_type, country, 0.0, base_time.isoformat())

    # ── 1. STRUCTURING pattern (smurfing below $10k threshold) ──────────────
    structuring_sender = random_account()
    structuring_name = random_name()
    add_account(structuring_sender, structuring_name, "personal", "US")
    structuring_receivers = [random_account() for _ in range(4)]
    for r in structuring_receivers:
        add_account(r, random_name(), "personal", random.choice(["US", "UK"]))

    struct_base = base_time + timedelta(days=random.randint(5, 15))
    for i in range(12):
        amount = _jitter_amount(random.uniform(8500, 9800))
        recv = random.choice(structuring_receivers)
        # Vary the hour gap with noise so timestamps aren't evenly spaced
        gap_hours = random.uniform(1.5, 5.0)
        t = _jitter_time(struct_base + timedelta(hours=i * gap_hours))
        txs.append((
            str(uuid.uuid4()), t.isoformat(), structuring_sender, structuring_name,
            recv, accounts[recv][1], amount, _random_currency("USD"), "wire_transfer",
            "US", "US", random.choice(BANKS), _noisy_memo(), 1, "structuring"
        ))

    # ── 2. RAPID AGGREGATION pattern ────────────────────────────────────────
    agg_receiver = random_account()
    agg_name = random_name(is_business=True)
    add_account(agg_receiver, agg_name, "business", "US")
    agg_senders = [random_account() for _ in range(8)]
    for s in agg_senders:
        add_account(s, random_name(), "personal", random.choice(COUNTRIES[:6]))

    agg_base = base_time + timedelta(days=random.randint(20, 30))
    for i in range(15):
        s = random.choice(agg_senders)
        gap_min = random.uniform(20, 90)
        t = _jitter_time(agg_base + timedelta(minutes=i * gap_min))
        amount = _jitter_amount(random.uniform(1200, 8000))
        txs.append((
            str(uuid.uuid4()), t.isoformat(), s, accounts[s][1],
            agg_receiver, agg_name, amount, _random_currency("USD"), "ach_transfer",
            accounts[s][3], "US", random.choice(BANKS), _noisy_memo(), 1, "rapid_aggregation"
        ))

    # ── 3. LAYERING pattern (shell companies + international hops) ──────────
    layer_accounts = [random_account() for _ in range(6)]
    layer_names = [random_name(is_business=True) for _ in range(6)]
    layer_countries = ["US", "UK", "CH", "AE", "KY", "PA"]
    for i, acc in enumerate(layer_accounts):
        add_account(acc, layer_names[i], "business", layer_countries[i])

    layer_base = base_time + timedelta(days=random.randint(40, 55))
    amount_in = _jitter_amount(random.uniform(200000, 500000), pct=0.04)
    for i in range(len(layer_accounts) - 1):
        # Fade rate varies per hop (not uniform %) + gaussian noise
        fade_pct = random.uniform(0.86, 0.97)
        fade = _jitter_amount(amount_in * fade_pct, pct=0.02)
        day_gap = random.randint(1, 4)
        t = _jitter_time(layer_base + timedelta(days=i * day_gap), max_minutes=120)
        txs.append((
            str(uuid.uuid4()), t.isoformat(),
            layer_accounts[i], layer_names[i],
            layer_accounts[i + 1], layer_names[i + 1],
            fade, _random_currency("USD"), "international_wire",
            layer_countries[i], layer_countries[i + 1],
            random.choice(BANKS), _noisy_memo(), 1, "layering"
        ))
        amount_in = fade

    # ── 4. CLEAN / NORMAL transactions ──────────────────────────────────────
    clean_accounts = [random_account() for _ in range(20)]
    for acc in clean_accounts:
        add_account(acc, random_name(is_business=random.random() > 0.7), "mixed",
                    random.choice(COUNTRIES[:8]))

    for _ in range(120):
        s = random.choice(clean_accounts)
        r = random.choice(clean_accounts)
        if s == r:
            continue
        # Business hours skewed with occasional off-hours noise
        hour = int(random.gauss(13, 3))
        hour = max(6, min(22, hour))
        t = base_time + timedelta(
            days=random.randint(0, 89),
            hours=hour,
            minutes=random.randint(0, 59),
            seconds=random.randint(0, 59),
        )
        # Amount with log-normal distribution for more realistic variance
        base_amt = math.exp(random.gauss(7.5, 1.8))  # range roughly $50–$150k
        amount = round(min(max(base_amt, 50), 150000), 2)
        txs.append((
            str(uuid.uuid4()), t.isoformat(), s, accounts[s][1],
            r, accounts[r][1], amount, _random_currency("USD"),
            random.choice(["ach_transfer", "wire_transfer", "card_payment", "check"]),
            accounts[s][3], accounts[r][3], random.choice(BANKS),
            _noisy_memo(),
            0, None
        ))

    # ── Insert all ───────────────────────────────────────────────────────────
    c.executemany("""INSERT INTO transactions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", txs)
    c.executemany("""INSERT INTO accounts VALUES (?,?,?,?,?,?)""", accounts.values())
    conn.commit()
    conn.close()
    print(f"[DATA] Inserted {len(txs)} transactions into {db_path}")

if __name__ == "__main__":
    db_path = os.path.join(os.path.dirname(__file__), "..", "outputs", "aml.db")
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    generate_transactions(db_path)
