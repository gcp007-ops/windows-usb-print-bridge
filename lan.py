"""Publica uma fila USB na LAN privada ou executa um teste sem enviar papel."""
import ipaddress
import re
import json
import socket
import struct
import subprocess
import sys
import threading
from http.client import HTTPConnection
from http.server import HTTPServer
from unittest.mock import patch

import bridge_control as control
import airprint_bridge as ipp
import pymupdf
import win32ui

def network():
    script = """
    $ErrorActionPreference='Stop'
    $ids = (Get-NetAdapter -Physical | Where-Object Status -eq Up).ifIndex
    Get-NetConnectionProfile | Where-Object {
        $_.NetworkCategory -eq 'Private' -and $_.InterfaceIndex -in $ids
    } | ForEach-Object {
        Get-NetIPAddress -InterfaceIndex $_.InterfaceIndex -AddressFamily IPv4 |
        Where-Object AddressState -eq Preferred | Select-Object IPAddress,PrefixLength
    } | ConvertTo-Json -Compress
    """
    data = subprocess.check_output(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],timeout=25,
                                   creationflags=subprocess.CREATE_NO_WINDOW)
    item = json.loads(data.strip() or b'null')
    if not isinstance(item,dict):
        raise RuntimeError('Necessária uma única rede física privada com IPv4.')
    addr = ipaddress.ip_interface(f"{item['IPAddress']}/{item['PrefixLength']}")
    if not 16 <= addr.network.prefixlen <= 30 or not any(addr.ip in ipaddress.ip_network(n) for n in
            ('10.0.0.0/8','172.16.0.0/12','192.168.0.0/16')):
        raise RuntimeError('Verifique a sub-rede privada.')
    return addr

def usb_queues():
    rows = ipp.win32print.EnumPrinters(ipp.win32print.PRINTER_ENUM_LOCAL, None, 2)
    return sorted(
        (row["pPrinterName"], row["pPortName"], row["pDriverName"])
        for row in rows
        if re.fullmatch(r"(USB|DOT4_?)[0-9]+", row.get("pPortName") or "", re.I)
        and not row.get("pServerName")
        and not row["pPrinterName"].startswith("\\")
    )


def select_queue(queues, requested=None):
    if requested:
        queues = [q for q in queues if q[0].casefold() == requested.casefold()]
    if not queues:
        raise RuntimeError("Fila USB não encontrada / No matching USB queue. Use --list.")
    if len(queues) != 1:
        raise RuntimeError("Escolha uma fila / Choose one queue: --printer NAME")
    return queues[0]


class LocalServer(HTTPServer):
    allow_reuse_address = False

    @staticmethod
    def check_target():
        pass  # Loopback test server has no physical target.

    @staticmethod
    def disconnect(sock):
        try:
            sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    def finish_request(self, request, client_address):
        deadline = threading.Timer(120, self.disconnect, args=(request,))
        deadline.daemon = True
        self.upload_deadline = deadline
        deadline.start()
        try:
            super().finish_request(request, client_address)
        finally:
            deadline.cancel()

    def verify_request(self, sock, client):
        sock.settimeout(25)
        return ipaddress.ip_address(client[0]) in self.lan

def server(addr, name, port):
    handler = type('Printer',(ipp.IPPRequestHandler,),dict(printer_name=name,host_ip=str(addr.ip)))
    srv = LocalServer((str(addr.ip), port),handler)
    srv.lan = addr.network
    return srv

def test():
    from pathlib import Path
    with server(ipaddress.ip_interface('127.0.0.1/32'),'Test USB',0) as srv, \
            patch.object(ipp,'is_color_printer',return_value=True), \
            patch.object(ipp,'spool_to_printer') as spool:
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        doc = pymupdf.open()
        doc.new_page().insert_text((40,40),'Test USB')
        pdf = doc.tobytes()
        def check(path, name, **kwargs):
            if Path(path).read_bytes()!=pdf or name!='Test USB':
                raise ValueError('PDF ou fila incorretos')
        spool.side_effect=check
        for op in (11,4,2):
            body = struct.pack('!BBHIB',2,0,op,123,1)
            for tag,key,val in [(71,'attributes-charset',b'utf-8'),(72,'attributes-natural-language',b'pt'),(69,'printer-uri',b'ipp://localhost/ipp/print'),(73,'document-format',b'application/pdf')]:
                body += ipp._encode_attribute(tag,key,val)
            body += b'\x03' + (pdf if op==2 else b'')
            conn = HTTPConnection(*srv.server_address,timeout=8)
            conn.request('POST','/ipp/print',[body] if op==2 else body,{'Content-Type':'application/ipp'},encode_chunked=op==2)
            response=conn.getresponse()
            out=response.read()
            if response.status!=200 or out[2:8]!=struct.pack('!HI',0,123) or (op==11 and b'image/urf' not in out):
                raise RuntimeError(str((op,response.status,out[:50])))
            conn.close()
        spool.assert_called_once()
        srv.shutdown()
    print('OK: IPP, atributos, validação e PDF em blocos. Fila simulada.')

def main():
    import argparse
    parser = argparse.ArgumentParser(description="Windows USB Print Bridge | Windows USB to IPP")
    parser.add_argument("--teste", "--test", action="store_true", help="Local self-test without printing")
    parser.add_argument("--check", action="store_true", help="Check USB and LAN without publishing")
    parser.add_argument("--list", action="store_true", help="List local USB queues")
    parser.add_argument("--printer", help="Exact Windows queue name")
    parser.add_argument("--choose", action="store_true", help="Select the printer interactively")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--background",action="store_true",help="Start without a persistent console")
    mode.add_argument("--offer-background",action="store_true",help="Ask whether to run in background")
    mode.add_argument("--status",action="store_true",help="Report local session status")
    mode.add_argument("--stop",action="store_true",help="Request a graceful local stop")
    args = parser.parse_args()
    if args.status or args.stop:
        print(control.state(stop=args.stop))
        return
    if args.teste:
        return test()
    queues = usb_queues()
    if args.list or args.choose:
        for index,(label,port,driver) in enumerate(queues,1):
            print(f"[{index}] {label} | {port} | {driver}")
        if args.list:
            if not queues:
                print("Nenhuma fila USB / No USB queues")
            return
        if queues:
            answer=input("Número da impressora / Printer number: ").strip()
            if not answer.isdecimal() or not 1 <= int(answer) <= len(queues):
                raise RuntimeError("Seleção inválida / Invalid selection")
            args.printer=queues[int(answer)-1][0]
    chosen=select_queue(queues,args.printer)
    name=chosen[0]
    addr=network()
    if args.check:
        print(name, addr)
        return
    if args.choose:
        print(f"{name} | LAN {addr.network} | Sem senha / No password | IPP sem criptografia / Unencrypted IPP")
        if input("Publicar? / Share? [s/y] ").strip().lower() not in ("s","y"):
            return
    if args.background or (args.offer_background and
            input("Sem janela? / Run in background? [s/y, Enter = console] ").strip().lower() in ("s","y")):
        return control.launch(name, tray=True)
    def check_target():
        if network()!=addr or select_queue(usb_queues(),name)!=chosen:
            raise RuntimeError("Rede ou fila alterada / Network or queue changed")

    with server(addr,name,631) as srv:
        srv.check_target = check_target
        ad = ipp.MDNSAdvertiser(name,addr,631)
        handle = None
        try:
            ad.register()
            handle = control.register()
            print(f'{name} disponível sem senha em {addr.network}\nipp://{addr.ip}:631/ipp/print\nCtrl+C para encerrar.')
            srv.timeout=1
            import time
            expiry=time.monotonic()+10
            while not control.stopping(handle):
                if time.monotonic()>expiry:
                    check_target()
                    expiry=time.monotonic()+10
                srv.handle_request()
        finally:
            try:
                ad.unregister()
            finally:
                # Do not advertise an offline state until the listener is closed.
                srv.server_close()
                if handle is not None:
                    handle.Close()

if __name__=='__main__':
    try:
        main()
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        ipp.logger.exception('Bridge stopped')
        print('Falha:',exc)
        if len(sys.argv)==1 and sys.stdin and sys.stdin.isatty():
            input('Enter para fechar.')
        sys.exit(1)
