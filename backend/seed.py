"""
Standalone seed script: py seed.py  (run from backend/)
init_db() also calls this automatically on first boot.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.database.db import init_db, get_conn
from app.database.seed_data import seed


def run():
    init_db()  # creates tables; auto-seeds if empty

    conn = get_conn()
    count = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    conn.close()
    print(f"DB ready — {count} customers loaded.")


if __name__ == "__main__":
    run()
