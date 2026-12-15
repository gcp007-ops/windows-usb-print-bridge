"""Windows session controls. No management port and no process termination."""
import os
import uuid
import subprocess
import sys
import time
from pathlib import Path

import pywintypes
import win32api
import win32con
import win32event

EVENT = r"Local\WindowsUsbPrintBridge.Stop.v1"
ROOT = Path(__file__).resolve().parent


def register():
    handle = win32event.CreateEvent(None, True, False, EVENT)
    if win32api.GetLastError() == 183:
        handle.Close()
        raise RuntimeError("A ponte já está ativa / Bridge already running")
    signal_ready()
    return handle


def signal_ready():
    ready = os.environ.pop("USB_BRIDGE_READY", None)
    if ready:
        signal = win32event.OpenEvent(win32con.EVENT_MODIFY_STATE, False, ready)
        try:
            win32event.SetEvent(signal)
        finally:
            signal.Close()


def stopping(handle):
    return win32event.WaitForSingleObject(handle, 0) == win32event.WAIT_OBJECT_0


def state(stop=False):
    try:
        handle = win32event.OpenEvent(
            win32con.SYNCHRONIZE | win32con.EVENT_MODIFY_STATE, False, EVENT
        )
    except pywintypes.error as exc:
        if exc.winerror == 2:
            return "offline"
        raise
    try:
        if stop:
            win32event.SetEvent(handle)
        return "stopping" if stopping(handle) else "running"
    finally:
        handle.Close()


def launch(name, wait=False, *, tray=False):
    if state() != "offline":
        raise RuntimeError("A ponte já está ativa / Bridge already running")
    python = Path(sys.executable).with_name("python.exe")
    command = [str(python), "-u", str(ROOT / "lan.py")]
    if tray:
        command = [str(python.with_name("pythonw.exe")), str(ROOT / "quiet.pyw")]
    folder = Path(os.environ["LOCALAPPDATA"]) / "WindowsUsbPrintBridge"
    folder.mkdir(exist_ok=True)
    ready_name = EVENT + "." + uuid.uuid4().hex
    signal = win32event.CreateEvent(None, True, False, ready_name)
    try:
        with (folder / "startup.log").open("ab") as errors:
            child = subprocess.Popen(
                command + ["--printer", name],
                cwd=ROOT, creationflags=subprocess.CREATE_NO_WINDOW,
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=errors,
                env=dict(os.environ, USB_BRIDGE_READY=ready_name),
            )
        if wait:
            return child.wait()
        until = time.monotonic() + 45
        while time.monotonic() < until:
            if child.poll() is not None:
                raise RuntimeError(f"Falha ao iniciar / Startup failed. Logs: {folder}")
            if win32event.WaitForSingleObject(signal, 250) == win32event.WAIT_OBJECT_0:
                print("Ponte ativa / Running. Ícone ao lado do relógio / System tray icon.")
                return
    finally:
        signal.Close()
    raise RuntimeError("Início ainda não confirmado / Startup pending. Use Control.cmd")


def control_panel():
    current = state()
    print({"offline":"Inativa / Offline", "running":"Ativa / Running",
           "stopping":"Encerrando / Stopping"}[current])
    if current == "running":
        if input("Digite STOP para encerrar / Type STOP to stop: ").strip().upper() == "STOP":
            state(stop=True)
            print("Encerramento solicitado / Stop requested. Aguarde o trabalho atual / Wait for current job.")


if __name__ == "__main__":
    control_panel()
