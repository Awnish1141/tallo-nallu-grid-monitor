# Tallo Nallu Grid Monitor

Live monitoring of a low-voltage electricity network in Tallo Nallu, Nepal. The program reads 13 smart meters, estimates the load at 116 connections, runs a power flow in OpenDSS, and shows the voltage at each bus on a map.

It helps answer two questions that the meters alone cannot:

- What is the voltage at the places that have no meter?
- How closely does the simulated network match the measured one?

## Voltage map

![Map of the Tallo Nallu network with each bus coloured by voltage](Screenshot%202024-09-05%20110606.png)

Each dot is a bus in the network, coloured by its simulated voltage. Green is normal, yellow and red are low, and blue and maroon are high. Clicking a dot shows the bus name and its voltage.

## Measured voltage

![Line chart of the three phase voltages at the main meter](images/voltage_map.png)

Voltage of each phase at the main meter (SM).

## How it works

```mermaid
flowchart LR
    A[13 smart meters] -->|IAMMETER API| B[(SQLite database)]
    B --> C[Share power between 116 loads]
    C --> D[OpenDSS power flow]
    D --> E[Voltage map]
    D --> F[Measured and simulated voltage CSV]
```

1. **Collect.** Every 5 minutes, voltage, current, power and energy are read from each meter and stored.
2. **Allocate.** The network is split into six metered zones. Each zone's power is its own meter reading minus the meters downstream of it. That power is shared between the zone's loads in proportion to their connection capacity.
3. **Simulate.** OpenDSS solves the network using the measured source voltage and the allocated loads.
4. **Show.** Each bus is drawn on an interactive map and coloured by voltage.

| Zone | Power | Loads |
|---|---|---|
| main | SM − SM1 − SM5 − SM6 | 34 |
| area_1 | SM5 | 23 |
| area_12 | SM6 | 20 |
| area_3 | SM1 − SM10 | 10 |
| area_31 | SM10 − SM11 | 21 |
| area_32 | SM11 | 8 |

| Colour | Voltage (pu) |
|---|---|
| Red | below 0.90 |
| Yellow | 0.90 to 0.95 |
| Green | 0.95 to 1.00 |
| Blue | 1.00 to 1.05 |
| Maroon | above 1.05 |

## Setup

You need Windows and Python 3.10 or newer. You also need your own IAMMETER account and OpenDSS model, because the network data is private and is not in this repository.

```bash
pip install -r requirements.txt
copy .env.example .env
copy meters.example.json meters.json
```

Then:

1. In `.env`, set `IAMMETER_TOKEN` and `DSS_FILE`.
2. In `meters.json`, enter the serial number of each meter.
3. Add the bus coordinates described in [data/README.md](data/README.md).

## Usage

```bash
python main.py run                      # collect and simulate continuously
python main.py collect                  # only collect readings
python main.py simulate --once          # one simulation from stored readings
python main.py plot --meter SM SM3      # plot today's voltage
```

Results are written to `outputs/`:

| File | Contents |
|---|---|
| `voltage_map.html` | Interactive map, opens in a browser |
| `voltage_comparison.csv` | Measured and simulated voltage at each meter |
| `bus_voltages.geojson` | Bus voltages for use in QGIS |
| `voltages.csv`, `currents.csv`, `powers.csv` | OpenDSS results |

## Project structure

```
main.py                 Command line entry point
gridmonitor/
  network.py            Meters, zones and load capacities
  collector.py          IAMMETER API client
  database.py           SQLite storage
  simulation.py         Load allocation and OpenDSS power flow
  mapping.py            Voltage map
  plots.py              Daily voltage plots
  config.py             Settings from .env
tests/                  Tests with invented data
```

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

The tests run a full simulation on a small made-up circuit, so they need no meters or private data.

## Limitations

- Power at each connection is estimated from its capacity, not measured.
- Simulated voltage is for phase 1, while the three-phase meter values are an average of all phases.
- The estimated tap position is logged only. The simulated transformer stays at 1.0 pu.

## Built with

Python, OpenDSS, pandas, Folium, SQLite and Matplotlib.
