# Windows USB Print Bridge

[Português](README.md) · [Download v0.1.2](https://github.com/gcp007-ops/windows-usb-print-bridge/releases/tag/v0.1.2) · [Licenses](NOTICE.md)

Share a USB printer from a Windows PC with devices on the same trusted LAN. The bridge advertises the queue over DNS-SD, receives IPP jobs, renders pages and sends them to the installed Windows driver. The printer does not need its own Wi-Fi connection.

**Experimental release.** The original deployment printed on an Epson EcoTank L4260 from macOS and Android with Mopria. The generic edition was tested for queue detection and protocol handling. Other printers, iPhones and iPads still need physical testing. This independent project has no Apple or Mopria certification.

## Quick start

1. On Windows 11 x64 install [64-bit Python 3.14](https://www.python.org/downloads/windows/) with the `py` command. Check that Windows can print locally.
2. Use a single physical adapter on a trusted private network. Extract the release ZIP into a writable directory.
3. Run **Start.cmd** as a regular user. On first launch it downloads dependencies from PyPI into an isolated environment and runs a paperless self-test.
4. Select a printer and confirm sharing with **y**. At **Run in background?** press **y** to use the tray icon or **Enter** to keep the console open. Keep the PC awake.
5. Add the printer on macOS, use Share → Print on iOS, or try the default Android print service or [Mopria Print Service](https://mopria.org/print-from-android). Start with one page.

## System tray

In background mode look for a blue printer near the clock. Open **^** to find hidden icons. Left-click to see the Windows printer status, port and job count. Right-click for **Start**, **Stop**, **Restart** and **Stop and exit**. Stop leaves the icon available. Stop and exit also closes the tray controller until you launch it again.

Green means sharing is active, gray means stopped and amber means busy. These indicators do not confirm physical output. Stop waits for the current request. Jobs already submitted to Windows remain in the spooler. Control.cmd is still available in the same session. In console mode use Ctrl+C when idle.

## Privacy and troubleshooting

**Anyone on the subnet can print.** IPP traffic is unencrypted and unauthenticated. Queue and computer names appear on the LAN. Use a trusted private IPv4 LAN (/16 through /30). Never forward these ports to the internet. The bridge uses temporary files. Errors may contain local paths in `%LOCALAPPDATA%\WindowsUsbPrintBridge\airprint_bridge.log`. Redact reports before sharing.

The launcher does not change Windows Firewall. If needed, scope inbound access to the Python runtime, Private profile, physical interface and local subnet for TCP 631 (IPP) and UDP 5353 (mDNS). Explicit block rules may override allows. Other programs using that Python runtime could share the same permissions on those ports. Keep Windows security controls enabled.

Open `http://PC-IP:631/` on the client. If unreachable, check firewall rules, VPN, guest Wi-Fi and client isolation. If reachable but undiscovered, check multicast or add `ipp://PC-IP:631/ipp/print` manually. Check paused client queues and the Windows queue before retrying. IPP acceptance indicates submission to Windows. Physical output and cancellation after submission are not tracked.

One local queue at a time, ports matching USB, DOT4 or DOT4_ followed by digits. Simplex, generic paper settings, 64 MiB per request and a 120-second upload limit. Advertised formats include PDF, JPEG, PNG, URF and PWG Raster. Driver support varies. No scanning, ink monitoring or automatic service installation. See [operation and testing](USAGE.md).

Based on [Salman Asmat’s Windows-AirPrint-Bridge](https://github.com/salmanasmat/Windows-AirPrint-Bridge/tree/431cd10e55bc09a74bdc186c367ff56514261710). [GPLv3](LICENSE) · [Third-party notices and corresponding source](NOTICE.md).
