"""Supervise a windowless print process from Windows Task Scheduler."""
import argparse
import logging
import os
from pathlib import Path

if __name__ == "__main__":
    folder = Path(os.environ["LOCALAPPDATA"]) / "WindowsUsbPrintBridge"
    folder.mkdir(exist_ok=True)
    logging.basicConfig(filename=folder / "launcher.log", encoding="utf-8")
    try:
        from bridge_control import launch
        parser = argparse.ArgumentParser()
        parser.add_argument("--printer", required=True)
        result = launch(parser.parse_args().printer, wait=True)
        if result:
            logging.error("Bridge exited with status %s. See airprint_bridge.log", result)
        raise SystemExit(result)
    except Exception:
        logging.exception("Could not start Windows USB Print Bridge")
        raise SystemExit(1)
