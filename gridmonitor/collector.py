"""Download readings from the IAMMETER cloud API."""

import logging
import time
from datetime import datetime

import requests

from . import config, database

log = logging.getLogger(__name__)


def parse(payload):
    """Turn an API response into (timestamp, {column: value}).

    Each phase is a list that starts with voltage, current, power and energy.
    """
    data = payload["data"]
    timestamp = datetime.strptime(data["localTime"], "%Y/%m/%d %H:%M:%S")
    reading = {}
    for phase, values in zip("abc", data["values"]):
        for quantity, value in zip("VIPE", values):
            reading[quantity + phase] = value
    return timestamp.strftime(database.TIME_FORMAT), reading


def collect_once(conn, serials, token):
    for meter, serial in serials.items():
        try:
            response = requests.get(
                config.API_URL.format(serial=serial),
                headers={"token": token},
                timeout=config.REQUEST_TIMEOUT,
            )
            response.raise_for_status()
            timestamp, reading = parse(response.json())
        except (requests.RequestException, KeyError, ValueError, TypeError) as error:
            # Log the type only: the full message contains the meter serial.
            log.warning("%s: no reading (%s)", meter, type(error).__name__)
            continue

        if timestamp == database.last_timestamp(conn, meter):
            # The meter has not reported since last time: record the gap.
            reading = {}
        database.insert(conn, meter, timestamp, reading)
        log.info("%s: %s at %s", meter, "stored" if reading else "no new data", timestamp)


def run():
    token, serials = config.api_token(), config.meter_serials()
    with database.connect(config.DATABASE) as conn:
        while True:
            collect_once(conn, serials, token)
            time.sleep(config.INTERVAL_SECONDS)
