"""Paths, allowed values and detection thresholds (tune them here)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

AS_OF = "2026-12-22"  # transactions dated after this are invalid

MODES = {"upi": "UPI", "atm": "ATM", "neft": "NEFT", "imps": "IMPS", "card": "Card"}
TYPES = {"credit": "Credit", "debit": "Debit", "cr": "Credit", "dr": "Debit"}
STATUSES = {"success": "Success", "failed": "Failed", "pending": "Pending"}

# City -> (latitude, longitude), used by rule R04
CITIES = {
    "Hyderabad": (17.385, 78.487), "Kurnool": (15.828, 78.037),
    "Vijayawada": (16.506, 80.648), "Bengaluru": (12.972, 77.595),
    "Chennai": (13.083, 80.270), "Mumbai": (19.076, 72.878),
    "Delhi": (28.614, 77.209), "Kolkata": (22.573, 88.364),
}

R01_LOW, R01_MEDIUM, R01_HIGH = 50_000, 100_000, 500_000  # rupees
R02_WINDOW_SEC, R02_MIN_COUNT, R02_MEDIUM_COUNT = 600, 3, 5
R03_DAILY_LIMIT, R03_HIGH_LIMIT = 10, 20  # flagged when count > limit
R04_DISTANCE_KM, R04_WINDOW_SEC = 500, 3600
R04_PHYSICAL_MODES = ("ATM", "Card")
R05_FAILS, R05_WINDOW_SEC = 3, 1800
R07_MULTIPLIER, R07_HIGH_MULTIPLIER = 3, 5
R07_MIN_HISTORY_DAYS, R07_MIN_AMOUNT = 5, 25_000
