"""Static description of the Tallo Nallu network: meters, zones and loads."""

from dataclasses import dataclass

NOMINAL_VOLTAGE = 230.94  # phase-to-neutral volts, equal to 1.0 pu

THREE_PHASE_METERS = ("SM", "SM1", "SM2")

# Each smart meter and the OpenDSS bus its reading is compared with.
METER_BUS = {
    "SM": "A84",
    "SM1": "A84",
    "SM2": "LTP5",
    "SM3": "H77",
    "SM4": "H15",
    "SM5": "LT9",
    "SM6": "LT9",
    "SM7": "H51",
    "SM8": "H40",
    "SM9": "H21",
    "SM10": "LT6P",
    "SM11": "LT16P",
    "SM12": "H115",
}


@dataclass(frozen=True)
class Zone:
    """Loads fed through one meter, excluding those behind downstream meters."""

    name: str
    meter: str
    downstream: tuple
    capacities: dict  # load name -> connection capacity, used as a weight


ZONES = (
    Zone(
        name="main",
        meter="SM",
        downstream=("SM1", "SM5", "SM6"),
        capacities={
            "H1": 6, "H65": 6, "School": 6, "H11": 6, "H12": 6, "H2": 6,
            "H3": 6, "H4": 6, "H5": 6, "H6": 6, "H7": 6, "H8": 6,
            "H9": 6, "H10": 6, "H13": 6, "H15": 6, "H16": 16, "H17": 6,
            "H18": 6, "H66": 6, "H14": 16, "H67": 6, "H68": 6, "H69": 6,
            "H70": 6, "H71": 6, "H72": 6, "H73": 6, "H74": 6, "H75": 6,
            "H76": 6, "H77": 6, "H78": 6, "H79": 6,
        },
    ),
    Zone(
        name="area_1",
        meter="SM5",
        downstream=(),
        capacities={
            "H41": 6, "H40": 6, "H39": 6, "H38": 6, "H37": 6, "H36": 6,
            "H35": 6, "H34": 6, "H19": 10, "H20": 10, "H21": 6, "H33": 6,
            "H23": 6, "H22": 6, "H24": 6, "H26": 6, "H25": 10, "H29": 6,
            "H30": 6, "H31": 6, "H32": 6, "H28": 6, "H27": 16,
        },
    ),
    Zone(
        name="area_12",
        meter="SM6",
        downstream=(),
        capacities={
            "H43": 6, "H42": 6, "H44": 6, "H62": 6, "H63": 6, "H64": 6,
            "H46": 6, "H47": 6, "H48": 6, "H49": 6, "H45": 10, "H50": 6,
            "H57": 6, "H58": 6, "H56": 10, "H53": 6, "H55": 6, "H54": 6,
            "H52": 6, "H51": 6,
        },
    ),
    Zone(
        name="area_3",
        meter="SM1",
        downstream=("SM10",),
        capacities={
            "H84": 16, "H85": 6, "H86": 6, "H87": 6, "H88": 6, "H89": 6,
            "H90": 6, "H59": 6, "H60": 6, "H61": 6,
        },
    ),
    Zone(
        name="area_31",
        meter="SM10",
        downstream=("SM11",),
        capacities={
            "H91": 6, "H92": 6, "H93": 6, "H94": 6, "H95": 6, "H97": 6,
            "H96": 6, "H98": 6, "H100": 6, "H99": 6, "H101": 6, "H102": 6,
            "H103": 16, "H104": 16, "H105": 6, "H110": 6, "H111": 6, "H114": 6,
            "H106": 6, "H107": 6, "H108": 6,
        },
    ),
    Zone(
        name="area_32",
        meter="SM11",
        downstream=(),
        capacities={
            "H112": 6, "H113": 6, "H109": 6, "H119": 6, "H117": 6, "H118": 6,
            "H115": 16, "H116": 16,
        },
    ),
)
