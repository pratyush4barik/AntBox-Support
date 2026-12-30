"""
Shared pytest configuration for the OpsLedger eval suite.
Adds backend/ to sys.path so `from app.xxx import yyy` resolves.
"""
import sys
from pathlib import Path

# Insert backend/ so app.* imports resolve regardless of CWD
BACKEND = Path(__file__).parent.parent
sys.path.insert(0, str(BACKEND))
