"""Share measured power between the loads and solve the network in OpenDSS."""

import csv
import logging
import math
import time
from datetime import datetime, timedelta

import pandas as pd

from . import config, database, mapping
from .network import METER_BUS, NOMINAL_VOLTAGE, THREE_PHASE_METERS, ZONES

log = logging.getLogger(__name__)
STALE_AFTER = timedelta(minutes=30)


def read_meters(conn):
    """Return power (kW), voltage (pu) and time for every meter.

    Returns None when a meter has no usable reading yet.
    """
    result = {}
    for meter in METER_BUS:
        row = database.latest(conn, meter)
        if row is None:
            log.warning("Waiting for the first reading from %s", meter)
            return None
        phases = "abc" if meter in THREE_PHASE_METERS else "a"
        result[meter] = {
            "kw": sum(float(row["P" + p]) for p in phases) / 1000,
            "pu": sum(float(row["V" + p]) for p in phases) / (len(phases) * NOMINAL_VOLTAGE),
            "timestamp": row["timestamp"],
        }
    newest = max(m["timestamp"] for m in result.values())
    limit = datetime.strptime(newest, database.TIME_FORMAT) - STALE_AFTER
    for meter, m in result.items():
        if datetime.strptime(m["timestamp"], database.TIME_FORMAT) < limit:
            log.warning("%s is using an old reading from %s", meter, m["timestamp"])
    return result


def allocate_loads(kw):
    """Split each zone's power between its loads in proportion to capacity."""
    loads = {}
    for zone in ZONES:
        zone_kw = kw[zone.meter] - sum(kw[m] for m in zone.downstream)
        if zone_kw < 0:
            log.warning("Zone %s has negative power: %.2f kW", zone.name, zone_kw)
        total = sum(zone.capacities.values())
        for load, capacity in zone.capacities.items():
            loads[load] = zone_kw * capacity / total
    return loads


def estimate_tap(voltage_pu, target=1.0, vmin=0.8, vmax=1.05, taps=8):
    """Estimate the tap position for a source voltage.

    The result is only logged. The simulation keeps the transformer at 1.0 pu.
    """
    down_step, up_step = (target - vmin) / taps, (vmax - target) / taps
    error = voltage_pu - target
    steps = error / (down_step if error < 0 else up_step)
    position = min(math.ceil(abs(1.0 - down_step + steps)), taps)
    return -position if steps < 0 else position


def open_engine():
    import py_dss_interface

    if config.OPENDSS_DIR:
        return py_dss_interface.DSSDLL(config.OPENDSS_DIR)
    return py_dss_interface.DSSDLL()


def solve(dss, dss_file, source_pu, loads, output_dir):
    """Run one power flow and return the bus voltages as a DataFrame."""
    dss.text(f"compile [{dss_file}]")
    dss.text(f"edit Vsource.SOURCE pu={source_pu}")
    dss.text("edit Transformer.T1 wdg=1 Tap=1.0")
    for load, kw in loads.items():
        dss.text(f"edit Load.{load} kW={kw}")
    dss.text("solve")

    for name in ("Voltages", "Currents", "Powers"):
        dss.text(f'Export {name} "{output_dir / (name.lower() + ".csv")}"')
    voltages = pd.read_csv(output_dir / "voltages.csv", skipinitialspace=True)
    voltages.columns = voltages.columns.str.strip()
    voltages["Bus"] = voltages["Bus"].astype(str).str.strip().str.upper()
    return voltages


def log_comparison(path, timestamp, meters, voltages):
    """Append measured and simulated voltage for every meter to a CSV file."""
    simulated = voltages.set_index("Bus")["pu1"]
    row = {"timestamp": timestamp, "estimated_tap": estimate_tap(meters["SM"]["pu"])}
    for meter, bus in METER_BUS.items():
        row[f"{meter}_simulated_pu"] = simulated[bus]
        row[f"{meter}_measured_pu"] = meters[meter]["pu"]
    for meter in THREE_PHASE_METERS:
        row[f"{meter}_kw"] = meters[meter]["kw"]

    is_new = not path.exists()
    with open(path, "a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=row)
        if is_new:
            writer.writeheader()
        writer.writerow(row)


def simulate_once(conn, dss):
    meters = read_meters(conn)
    if meters is None:
        return False
    timestamp = max(m["timestamp"] for m in meters.values())
    loads = allocate_loads({name: m["kw"] for name, m in meters.items()})
    voltages = solve(dss, config.DSS_FILE, meters["SM"]["pu"], loads, config.OUTPUT_DIR)
    log_comparison(config.OUTPUT_DIR / "voltage_comparison.csv", timestamp, meters, voltages)
    mapping.build_map(
        voltages, config.BUS_COORDS, config.LINES_FILE, timestamp, config.OUTPUT_DIR
    )
    log.info("Map updated for %s", timestamp)
    return True


def run(once=False):
    if config.DSS_FILE is None or not config.DSS_FILE.exists():
        raise SystemExit("Set DSS_FILE in .env to your OpenDSS master file.")
    if not config.BUS_COORDS.exists():
        raise SystemExit(f"Bus coordinates not found: {config.BUS_COORDS}")
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    dss = open_engine()
    with database.connect(config.DATABASE) as conn:
        while True:
            done = simulate_once(conn, dss)
            if once:
                return
            time.sleep(config.INTERVAL_SECONDS if done else 30)
