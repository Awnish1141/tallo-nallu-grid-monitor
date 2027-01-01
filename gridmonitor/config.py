"""Settings, read from a local .env file so that secrets stay out of Git."""

import json
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _path(name, default=None):
    """Return an absolute path: OpenDSS changes the working directory."""
    value = os.getenv(name) or default
    if value is None:
        return None
    path = Path(value)
    return path if path.is_absolute() else ROOT / path


API_URL = "https://www.iammeter.com/api/v1/site/meterdata/{serial}"
INTERVAL_SECONDS = int(os.getenv("INTERVAL_SECONDS", "300"))
REQUEST_TIMEOUT = 30

DATABASE = _path("DATABASE", "meter_data1.db")
METERS_FILE = _path("METERS_FILE", "meters.json")
OUTPUT_DIR = _path("OUTPUT_DIR", "outputs")
BUS_COORDS = _path("BUS_COORDS", "data/bus_coords.csv")
LINES_FILE = _path("LINES_FILE", "data/lines.xlsx")
DSS_FILE = _path("DSS_FILE")
OPENDSS_DIR = os.getenv("OPENDSS_DIR") or None


def api_token():
    token = os.getenv("IAMMETER_TOKEN")
    if not token:
        raise SystemExit("IAMMETER_TOKEN is not set. Copy .env.example to .env and fill it in.")
    return token


def meter_serials():
    if not METERS_FILE.exists():
        raise SystemExit(f"{METERS_FILE} not found. Copy meters.example.json to meters.json.")
    return json.loads(METERS_FILE.read_text(encoding="utf-8"))
