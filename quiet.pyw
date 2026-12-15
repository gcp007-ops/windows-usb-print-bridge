"""Supervise a windowless print process from Windows Task Scheduler."""
import argparse
import logging
import os
from pathlib import Path

if __name__ == "__main__":
    folder = Path(os.environ["LOCALAPPDATA"]) / "WindowsUsbPrintBridge"
    folder.mkdir(exist_ok=True)
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(message)s', filename=folder / "launcher.log", encoding="utf-8")
    try:
        from tray import Tray
        parser = argparse.ArgumentParser()
        parser.add_argument("--printer", required=True)
        Tray(parser.parse_args().printer).run()
    except Exception:
        logging.exception("Could not start Windows USB Print Bridge")
        raise SystemExit(1)
