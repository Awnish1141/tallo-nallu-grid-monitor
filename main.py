"""Command line entry point. Run `python main.py --help` for usage."""

import argparse
import logging
import multiprocessing

from gridmonitor import collector, simulation
from gridmonitor.network import METER_BUS


def setup_logging():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def collect():
    setup_logging()
    collector.run()


def main():
    parser = argparse.ArgumentParser(description="Tallo Nallu grid monitor")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("run", help="collect readings and simulate continuously")
    commands.add_parser("collect", help="only collect meter readings")
    simulate = commands.add_parser("simulate", help="only simulate stored readings")
    simulate.add_argument("--once", action="store_true", help="run once and stop")
    plot = commands.add_parser("plot", help="plot one day of voltage")
    plot.add_argument("--meter", nargs="+", choices=list(METER_BUS), default=["SM"])
    plot.add_argument("--date", help="YYYY-MM-DD, default today")
    plot.add_argument("--save", help="save to this image file instead of showing it")
    args = parser.parse_args()
    setup_logging()

    if args.command == "collect":
        collector.run()
    elif args.command == "simulate":
        simulation.run(once=args.once)
    elif args.command == "plot":
        from gridmonitor.plots import plot_day

        plot_day(args.meter, args.date, args.save)
    else:
        worker = multiprocessing.Process(target=collect, daemon=True)
        worker.start()
        simulation.run()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
