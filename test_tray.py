"""Tests for the local tray. No real printer or print job required."""
import unittest
from unittest.mock import call, patch
import tray
import bridge_control as control


class TrayTests(unittest.TestCase):
    def test_restart_waits_until_stopped(self):
        with patch.object(control, "state", side_effect=["stopping", "stopping", "offline"]) as state, patch.object(control, "launch") as launch, patch("tray.time.sleep"):
            tray.execute(tray.RESTART, "Test")
            self.assertEqual(state.call_args_list, [call(stop=True), call(), call()])
            launch.assert_called_once_with("Test")

    def test_stop_does_not_restart(self):
        with patch.object(control, "state", side_effect=["stopping", "offline"]), patch.object(control, "launch") as launch:
            tray.execute(tray.STOP, "Test")
            launch.assert_not_called()

    def test_printer_problem_and_jobs(self):
        info = dict(Status=tray.spool.PRINTER_STATUS_PAPER_OUT, pPortName="USB001", cJobs=3)
        with patch.object(tray.spool, "OpenPrinter", return_value=12), patch.object(tray.spool,"GetPrinter",return_value=info), patch.object(tray.spool,"ClosePrinter") as close, patch.object(tray,"PT",True):
            result = tray.execute(tray.STATUS,"Test")
            self.assertIn("Sem papel", result)
            self.assertIn("fila: 3", result)
            self.assertIn("USB001", result)
            close.assert_called_once_with(12)

    def test_launcher_uses_windowless_python(self):
        with patch.object(control, "state", return_value="offline"), patch.object(control.subprocess, "Popen") as run:
            run.return_value.wait.return_value=0
            control.launch("Printer name",wait=True,tray=True)
            command=run.call_args.args[0]
            self.assertTrue(command[0].endswith("pythonw.exe"))
            self.assertTrue(command[1].endswith("quiet.pyw"))
            self.assertEqual(command[2:],["--printer","Printer name"])

    def test_native_icons(self):
        for key in ("running","busy","offline"):
            icon=tray.gui.LoadImage(0,str(control.ROOT/"icons"/(key+".ico")),tray.wc.IMAGE_ICON,16,16,tray.wc.LR_LOADFROMFILE)
            self.assertTrue(icon)
            tray.gui.DestroyIcon(icon)
