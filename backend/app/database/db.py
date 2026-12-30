import sqlite3
from pathlib import Path

DB_DIR = Path(__file__).parent.parent.parent
DB_PATH = DB_DIR / "opsledger.db"
LEGACY_DB_PATH = DB_DIR / "antbox.db"
_legacy_migration_checked = False


def _migrate_legacy_database() -> None:
    """Copy an existing AntBox database once, without replacing live OpsLedger data."""
    global _legacy_migration_checked
    if _legacy_migration_checked or not LEGACY_DB_PATH.exists():
        return

    target = sqlite3.connect(str(DB_PATH))
    try:
        existing_tables = target.execute(
            "SELECT COUNT(*) FROM sqlite_master "
            "WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        ).fetchone()[0]
        if existing_tables == 0:
            source = sqlite3.connect(str(LEGACY_DB_PATH))
            try:
                source.backup(target)
            finally:
                source.close()
    finally:
        target.close()
    _legacy_migration_checked = True


def get_conn() -> sqlite3.Connection:
    _migrate_legacy_database()
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    conn = get_conn()
    with conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS customers (
                customer_id   TEXT PRIMARY KEY,
                name          TEXT NOT NULL,
                email         TEXT NOT NULL,
                tier          TEXT NOT NULL CHECK(tier IN ('standard','premium','enterprise')),
                created_at    TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS orders (
                order_id        TEXT PRIMARY KEY,
                customer_id     TEXT NOT NULL REFERENCES customers(customer_id),
                product_name    TEXT NOT NULL,
                amount          REAL NOT NULL,
                status          TEXT NOT NULL,
                is_defective    INTEGER NOT NULL DEFAULT 0,
                ordered_at      TEXT NOT NULL,
                delivered_at    TEXT,
                customer_notes  TEXT
            );

            CREATE TABLE IF NOT EXISTS shipments (
                shipment_id   TEXT PRIMARY KEY,
                order_id      TEXT NOT NULL REFERENCES orders(order_id),
                carrier       TEXT NOT NULL,
                tracking_no   TEXT,
                status        TEXT NOT NULL,
                shipped_at    TEXT,
                delivered_at  TEXT
            );

            CREATE TABLE IF NOT EXISTS refunds (
                refund_id         TEXT PRIMARY KEY,
                order_id          TEXT NOT NULL REFERENCES orders(order_id),
                idempotency_key   TEXT NOT NULL UNIQUE,
                amount            REAL NOT NULL,
                status            TEXT NOT NULL CHECK(status IN ('pending','issued','failed')),
                reason            TEXT,
                created_at        TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                log_id      INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type  TEXT NOT NULL,
                order_id    TEXT,
                detail      TEXT,
                created_at  TEXT NOT NULL DEFAULT (datetime('now'))
            );
        """)

    # auto-seed on first boot
    conn2 = get_conn()
    empty = conn2.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 0
    if empty:
        from app.database.seed_data import seed
        seed(conn2)
    conn2.close()
