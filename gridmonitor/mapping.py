"""Draw bus voltages on an interactive map."""

import json

import folium
import pandas as pd

# (colour, legend text)
BANDS = (
    ("red", "Extreme low (below 0.90 pu)"),
    ("yellow", "Low (0.90 to 0.95 pu)"),
    ("green", "Normal (0.95 to 1.00 pu)"),
    ("blue", "High (1.00 to 1.05 pu)"),
    ("maroon", "Extreme high (above 1.05 pu)"),
)


def voltage_colour(pu):
    if pu < 0.90:
        return "red"
    if pu < 0.95:
        return "yellow"
    if pu <= 1.00:
        return "green"
    if pu <= 1.05:
        return "blue"
    return "maroon"


def _add_lines(fmap, lines_file):
    lines = pd.read_excel(lines_file).dropna(subset=["X_x", "Y_x", "X_y", "Y_y"])
    for _, line in lines.iterrows():
        folium.PolyLine(
            [(line["Y_x"], line["X_x"]), (line["Y_y"], line["X_y"])],
            color="black" if line["Status"] in (1, 3) else "gray",
            weight=1.5,
            tooltip=str(line["Name"]),
        ).add_to(fmap)


def _panel(position, content):
    return folium.Element(
        f'<div style="position:fixed;{position};z-index:9999;background:white;'
        f'border:2px solid grey;padding:8px;font-size:14px">{content}</div>'
    )


def build_map(voltages, coords_file, lines_file, timestamp, output_dir):
    """Write voltage_map.html and bus_voltages.geojson."""
    coords = pd.read_csv(coords_file, skipinitialspace=True)
    coords.columns = coords.columns.str.strip()
    coords["Bus"] = coords["Bus"].astype(str).str.strip().str.upper()
    buses = coords.merge(voltages[["Bus", "pu1"]], on="Bus")
    if buses.empty:
        raise ValueError("No bus in the coordinates file matches the simulation results")

    fmap = folium.Map(location=[buses["Y"].mean(), buses["X"].mean()], zoom_start=16)
    if lines_file and lines_file.exists():
        _add_lines(fmap, lines_file)

    features = []
    for bus in buses.itertuples():
        colour = voltage_colour(bus.pu1)
        folium.Circle(
            [bus.Y, bus.X],
            radius=5,
            color=colour,
            fill=True,
            fill_opacity=0.7,
            popup=f"Bus: {bus.Bus}<br>Voltage: {bus.pu1:.4f} pu",
        ).add_to(fmap)
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [bus.X, bus.Y]},
                "properties": {"bus": bus.Bus, "pu": bus.pu1},
            }
        )

    legend = "<br>".join(
        f'<span style="color:{colour}">&#9679;</span> {text}' for colour, text in BANDS
    )
    root = fmap.get_root().html
    root.add_child(_panel("bottom:20px;left:10px", legend))
    root.add_child(_panel("top:10px;left:60px", f"<b>Meter time:</b> {timestamp}"))

    fmap.save(str(output_dir / "voltage_map.html"))
    (output_dir / "bus_voltages.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": features}), encoding="utf-8"
    )
