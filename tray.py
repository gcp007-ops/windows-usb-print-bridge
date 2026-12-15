"""Native Windows tray controller. Stopping IPP leaves the menu available."""
import ctypes
import logging
import os
import threading
import time
from ctypes import wintypes as wt

import win32api
import win32con as wc
import win32event
import win32gui as gui
import win32print as spool

import bridge_control as control

TITLE = "Windows USB Print Bridge"
CLASS = "WindowsUSBPrintBridge.Tray"
CALLBACK = wc.WM_APP + 41
DONE = CALLBACK + 1
STATUS, START, STOP, RESTART, EXIT = range(1, 6)
PT = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 1023 == 22
user = ctypes.WinDLL("user32", use_last_error=True)
user.SetTimer.argtypes = (wt.HWND, ctypes.c_size_t, wt.UINT, ctypes.c_void_p)
user.SetTimer.restype = ctypes.c_size_t
user.KillTimer.argtypes = (wt.HWND, ctypes.c_size_t)
user.TrackPopupMenu.argtypes = (wt.HMENU, wt.UINT, ctypes.c_int, ctypes.c_int,
                               ctypes.c_int, wt.HWND, ctypes.c_void_p)
user.TrackPopupMenu.restype = wt.UINT


def tr(pt, en):
    return pt if PT else en


def printer_status(name):
    handle = spool.OpenPrinter(name)
    try:
        data = spool.GetPrinter(handle, 2)
    finally:
        spool.ClosePrinter(handle)
    flags = data["Status"]
    labels = [
        ("OFFLINE", "Desconectada", "Offline"),
        ("PAUSED", "Pausada", "Paused"),
        ("PAPER_OUT", "Sem papel", "Out of paper"),
        ("PAPER_JAM", "Papel preso", "Paper jam"),
        ("DOOR_OPEN", "Tampa aberta", "Cover open"),
        ("ERROR", "Erro", "Error"),
        ("USER_INTERVENTION", "Verificar impressora", "Needs attention"),
        ("PRINTING", "Imprimindo", "Printing"),
        ("BUSY", "Ocupada", "Busy"),
        ("PROCESSING", "Processando", "Processing"),
        ("WARMING_UP", "Aquecendo", "Warming up"),
        ("POWER_SAVE", "Economia de energia", "Power save"),
    ]
    states = [tr(pt, en) for key, pt, en in labels
              if flags & getattr(spool, "PRINTER_STATUS_" + key)]
    description = ", ".join(states) or (f"Status {flags}" if flags else "Normal")
    return (f"{name}  ·  {data['pPortName']}\n\n"
            + tr("Estado no Windows", "Windows status") + f": {description}\n"
            + tr("Trabalhos na fila", "Queued jobs") + f": {data['cJobs']}")


def execute(action, name):
    if action == STATUS:
        return printer_status(name)
    if action in (STOP, RESTART, EXIT):
        control.state(stop=True)
        deadline = time.monotonic() + 150
        while control.state() != "offline":
            if time.monotonic() >= deadline:
                raise TimeoutError(tr("Aguardando o trabalho atual. Tente novamente.",
                                      "Still waiting for the current job. Try again."))
            time.sleep(.25)
    if action in (START, RESTART):
        control.launch(name)


class Tray:
    def __init__(self, name):
        self.name = name
        self.logon = 'USB_BRIDGE_READY' not in os.environ
        self.busy = None
        self.result = None
        self.error = None
        self.last = None
        self.added = False
        self.icons = {}
        self.taskbar = gui.RegisterWindowMessage("TaskbarCreated")

    def refresh(self):
        status = control.state()
        key = "busy" if self.busy or status == "stopping" else status
        if self.added and key == self.last:
            return
        if key not in self.icons:
            size = win32api.GetSystemMetrics(wc.SM_CXSMICON)
            path = control.ROOT / "icons" / (key + ".ico")
            self.icons[key] = gui.LoadImage(0, str(path), wc.IMAGE_ICON, size, size,
                                           wc.LR_LOADFROMFILE)
        label = {"running": tr("Ativa", "Running"), "offline": tr("Parada", "Stopped"),
                 "busy": tr("Aguarde", "Working")}[key]
        data = (self.hwnd, 1, gui.NIF_ICON | gui.NIF_TIP | gui.NIF_MESSAGE,
                CALLBACK, self.icons[key], f"{TITLE} · {label} · {self.name}"[:60])
        try:
            gui.Shell_NotifyIcon(gui.NIM_MODIFY if self.added else gui.NIM_ADD, data)
        except gui.error:
            # Explorer may have kept the icon across a taskbar refresh.
            try:
                gui.Shell_NotifyIcon(gui.NIM_ADD if self.added else gui.NIM_MODIFY, data)
            except gui.error:
                if self.added:
                    logging.warning("Explorer tray unavailable, will retry")
                self.added = False
                return
        self.added = True
        self.last = key
        logging.info("Tray icon: %s", key)

    def begin(self, action):
        if self.busy:
            return
        self.busy = action
        self.refresh()

        def worker():
            try:
                attempts = 3 if action == START and self.logon else 1
                self.logon = False
                for attempt in range(attempts):
                    try:
                        self.result = execute(action, self.name)
                        break
                    except RuntimeError:
                        if attempt+1 == attempts or control.state() != "offline":
                            raise
                        logging.warning("Startup failed, retrying after 10 seconds")
                        time.sleep(10)
                if action == START:
                    control.signal_ready()
            except Exception as exc:
                logging.exception("Tray action failed")
                self.error = str(exc)
            finally:
                gui.PostMessage(self.hwnd, DONE, 0, 0)

        threading.Thread(target=worker, daemon=True).start()

    def finish(self):
        action, self.busy = self.busy, None
        self.refresh()
        if self.error:
            message, self.error = self.error, None
            if action == START and "USB_BRIDGE_READY" in os.environ:
                gui.DestroyWindow(self.hwnd)
                return
            gui.MessageBox(self.hwnd, message, TITLE, wc.MB_ICONERROR)
        elif action == EXIT:
            gui.DestroyWindow(self.hwnd)
        elif action == STATUS:
            gui.MessageBox(self.hwnd, self.result, TITLE, wc.MB_ICONINFORMATION)

    def menu(self):
        state = control.state()
        menu = gui.CreatePopupMenu()
        try:
            gui.AppendMenu(menu, wc.MF_GRAYED, 0, self.name.replace("&", "&&"))
            label = {"running": tr("Compartilhamento ativo", "Sharing enabled"),
                     "offline": tr("Compartilhamento parado", "Sharing stopped"),
                     "stopping": tr("Encerrando", "Stopping")}[state]
            gui.AppendMenu(menu, wc.MF_GRAYED, 0, tr("Aguarde…", "Working…") if self.busy else label)
            gui.AppendMenu(menu, wc.MF_SEPARATOR, 0, "")
            items = [(STATUS, tr("Estado da impressora", "Printer status"), True),
                     (START, tr("Iniciar", "Start"), state == "offline"),
                     (STOP, tr("Parar", "Stop"), state == "running"),
                     (RESTART, tr("Reiniciar", "Restart"), state == "running"),
                     (EXIT, tr("Parar e sair", "Stop and exit"), True)]
            for command, text, allowed in items:
                if command == EXIT:
                    gui.AppendMenu(menu, wc.MF_SEPARATOR, 0, "")
                gui.AppendMenu(menu, wc.MF_GRAYED if self.busy or not allowed else 0,
                               command, text)
            x, y = gui.GetCursorPos()
            try:
                gui.SetForegroundWindow(self.hwnd)
            except gui.error:
                logging.debug("Foreground activation unavailable")
            action = user.TrackPopupMenu(menu, wc.TPM_RIGHTBUTTON | wc.TPM_RETURNCMD,
                                         x, y, 0, self.hwnd, None)
            gui.PostMessage(self.hwnd, wc.WM_NULL, 0, 0)
        finally:
            gui.DestroyMenu(menu)
        if action:
            self.begin(action)

    def wndproc(self, hwnd, msg, wp, lp):
        if msg == CALLBACK:
            if lp == wc.WM_RBUTTONUP:
                self.menu()
            elif lp == wc.WM_LBUTTONUP:
                self.begin(STATUS)
        elif msg == DONE:
            self.finish()
        elif msg == self.taskbar:
            self.added = False
            self.refresh()
        elif msg == wc.WM_TIMER:
            self.refresh()
        elif msg == wc.WM_CLOSE:
            self.begin(EXIT)
        elif msg == wc.WM_DESTROY:
            user.KillTimer(hwnd, 1)
            if self.added:
                gui.Shell_NotifyIcon(gui.NIM_DELETE, (hwnd, 1))
            for icon in self.icons.values():
                gui.DestroyIcon(icon)
            gui.PostQuitMessage(0)
        else:
            return gui.DefWindowProc(hwnd, msg, wp, lp)
        return 0

    def run(self):
        guard = win32event.CreateMutex(None, False, control.EVENT + ".Tray")
        if win32api.GetLastError() == 183:
            raise RuntimeError(tr("Já existe um ícone na bandeja.", "Tray already running."))
        if control.state() != "offline":
            raise RuntimeError("Stop the console bridge before switching modes")
        window = gui.WNDCLASS()
        window.hInstance = win32api.GetModuleHandle(None)
        window.lpszClassName = CLASS
        window.lpfnWndProc = self.wndproc
        atom = gui.RegisterClass(window)
        self.hwnd = gui.CreateWindow(atom, TITLE, 0, 0, 0, 0, 0, 0, 0, window.hInstance, None)
        if not user.SetTimer(self.hwnd, 1, 2000, None):
            raise ctypes.WinError(ctypes.get_last_error())
        self.begin(START)
        gui.PumpMessages()
        guard.Close()
