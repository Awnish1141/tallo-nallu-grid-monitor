"""Plot one day of measured voltage."""

from datetime import date

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from . import config, database
from .network import THREE_PHASE_METERS


def plot_day(meters, day=None, save=None):
    day = day or date.today().isoformat()
    fig, ax = plt.subplots(figsize=(12, 6))
    with database.connect(config.DATABASE) as conn:
        for meter in meters:
            rows = conn.execute(
                "SELECT timestamp, Va, Vb, Vc FROM meter_dataNepal "
                "WHERE source_id = ? AND timestamp LIKE ? ORDER BY timestamp, id",
                (meter, f"{day}%"),
            ).fetchall()
            data = pd.DataFrame(rows, columns=["timestamp", "Va", "Vb", "Vc"])
            data = data.dropna(subset=["Va"])
            times = pd.to_datetime(data["timestamp"])
            for column in ("Va", "Vb", "Vc") if meter in THREE_PHASE_METERS else ("Va",):
                ax.plot(times, pd.to_numeric(data[column]), marker=".", label=f"{meter} {column}")
    ax.set(title=f"Tallo Nallu voltage, {day}", xlabel="Time", ylabel="Voltage (V)")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    ax.grid(True)
    ax.legend()
    fig.tight_layout()
    if save:
        fig.savefig(save, dpi=150)
    else:
        plt.show()
    plt.close(fig)
