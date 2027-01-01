"""SQLite storage for meter readings."""

import sqlite3
from contextlib import closing

TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
COLUMNS = ("Va", "Vb", "Vc", "Ia", "Ib", "Ic", "Pa", "Pb", "Pc", "Ea", "Eb", "Ec")


def connect(path):
    conn = sqlite3.connect(path, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute(
        "CREATE TABLE IF NOT EXISTS meter_dataNepal("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT, source_id TEXT, "
        + ", ".join(f"{c} TEXT" for c in COLUMNS)
        + ")"
    )
    conn.commit()
    return closing(conn)


def last_timestamp(conn, meter):
    row = conn.execute(
        "SELECT timestamp FROM meter_dataNepal WHERE source_id = ? "
        "ORDER BY timestamp DESC LIMIT 1",
        (meter,),
    ).fetchone()
    return row["timestamp"] if row else None


def insert(conn, meter, timestamp, reading):
    """Store a reading. Missing columns are saved as NULL."""
    names = ("timestamp", "source_id", *COLUMNS)
    values = (timestamp, meter, *(reading.get(c) for c in COLUMNS))
    conn.execute(
        f"INSERT INTO meter_dataNepal({', '.join(names)}) "
        f"VALUES({', '.join('?' * len(names))})",
        values,
    )
    conn.commit()


def latest(conn, meter):
    """Return the newest usable reading, skipping the blank rows."""
    return conn.execute(
        "SELECT * FROM meter_dataNepal WHERE source_id = ? "
        "AND Va IS NOT NULL AND Pa IS NOT NULL "
        "ORDER BY timestamp DESC, id DESC LIMIT 1",
        (meter,),
    ).fetchone()
