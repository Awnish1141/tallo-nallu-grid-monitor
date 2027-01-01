"""Tests use invented readings and a made-up circuit, not real network data."""

import pandas as pd
import pytest

from gridmonitor import collector, config, database, simulation
from gridmonitor.mapping import voltage_colour
from gridmonitor.network import METER_BUS, THREE_PHASE_METERS, ZONES

KW = {"SM": 40, "SM1": 15, "SM2": 8, "SM5": 6, "SM6": 5, "SM10": 9, "SM11": 3}
TIME = "2024-01-01 12:00:00"


def fill(conn):
    for meter in METER_BUS:
        phases = "abc" if meter in THREE_PHASE_METERS else "a"
        watts = KW.get(meter, 0.2) * 1000 / len(phases)
        reading = {"V" + p: 228 for p in phases} | {"P" + p: watts for p in phases}
        database.insert(conn, meter, TIME, reading)


def test_parse_three_phase_keeps_energy():
    values = [[230, 1, 200, 11], [231, 2, 300, 22], [232, 3, 400, 33]]
    timestamp, reading = collector.parse(
        {"data": {"localTime": "2024/01/01 12:00:00", "values": values}}
    )
    assert timestamp == TIME
    assert (reading["Pc"], reading["Ec"]) == (400, 33)


def test_blank_rows_are_skipped(tmp_path):
    with database.connect(tmp_path / "t.db") as conn:
        fill(conn)
        database.insert(conn, "SM", TIME, {})
        assert simulation.read_meters(conn)["SM"]["kw"] == pytest.approx(40)


def test_allocation_adds_up_to_the_main_meter():
    kw = {m: KW.get(m, 0.2) for m in METER_BUS}
    loads = simulation.allocate_loads(kw)
    assert len(loads) == sum(len(z.capacities) for z in ZONES) == 116
    assert sum(loads.values()) == pytest.approx(kw["SM"])
    assert loads["H16"] / loads["H1"] == pytest.approx(16 / 6)


@pytest.mark.parametrize(
    "pu, colour",
    [(0.89, "red"), (0.90, "yellow"), (0.95, "green"), (1.0, "green"), (1.05, "blue"), (1.06, "maroon")],
)
def test_voltage_colour(pu, colour):
    assert voltage_colour(pu) == colour


def test_full_simulation(tmp_path, monkeypatch):
    odd = pytest.importorskip("opendssdirect")

    class Engine:
        def text(self, command):
            return odd.Text.Command(command)

    loads = [name for zone in ZONES for name in zone.capacities]
    buses = list(dict.fromkeys(loads + list(METER_BUS.values())))
    dss_file = tmp_path / "test.dss"
    dss_file.write_text(
        "clear\nnew circuit.test basekv=11 bus1=src\n"
        "new transformer.T1 buses=(src,lv) kvs=(11,0.4) kvas=(100,100) conns=(delta,wye)\n"
        + "".join(f"new line.L{b} bus1=lv bus2={b} length=0.05 units=km r1=0.3 x1=0.1\n" for b in buses)
        + "".join(f"new load.{b} bus1={b} kv=0.4 kw=0.1 pf=0.95\n" for b in loads)
        + "set voltagebases=[11,0.4]\ncalcvoltagebases\n"
    )
    coords = tmp_path / "coords.csv"
    pd.DataFrame({"Bus": buses, "X": range(len(buses)), "Y": 1.0}).to_csv(coords, index=False)
    lines = tmp_path / "lines.xlsx"
    pd.DataFrame(
        [{"Name": "L1", "Status": s, "X_x": 1, "Y_x": 1, "X_y": 2, "Y_y": 1} for s in (1, 3, "S")]
    ).to_excel(lines, index=False)

    out = tmp_path / "my outputs"
    out.mkdir()
    for name, value in {"DSS_FILE": dss_file, "BUS_COORDS": coords, "LINES_FILE": lines, "OUTPUT_DIR": out}.items():
        monkeypatch.setattr(config, name, value)
    monkeypatch.chdir(tmp_path)

    with database.connect(tmp_path / "t.db") as conn:
        fill(conn)
        assert simulation.simulate_once(conn, Engine())
        assert simulation.simulate_once(conn, Engine())

    result = pd.read_csv(out / "voltage_comparison.csv")
    assert len(result) == 2
    assert 0.5 < result["SM12_simulated_pu"][0] < 1.0
    assert odd.Circuit.TotalPower()[0] == pytest.approx(-40, rel=0.1)
    assert TIME in (out / "voltage_map.html").read_text(encoding="utf-8")
