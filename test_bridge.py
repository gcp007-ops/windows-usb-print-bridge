import ipaddress
import unittest
from unittest.mock import patch, Mock
from dnslib import DNSRecord
import lan
from discovery import IPP, UNIVERSAL

class PrinterTest(unittest.TestCase):
    def test_generic_usb_only(self):
        rows = [dict(pPrinterName=n, pPortName=p, pDriverName="Office Driver") for n,p in
                [("Laser","USB001"),("Inkjet","DOT4_001"),("Ink","DOT4002"),("PDF","FILE:"),("LAN","WSD-test"),("Old","USB002,USB003")]]
        rows.append(dict(rows[0], pServerName="server"))
        with patch.object(lan.ipp.win32print, "EnumPrinters", return_value=rows):
            qs = lan.usb_queues()
        self.assertEqual([q[0] for q in qs], ["Ink","Inkjet","Laser"])
        self.assertEqual(lan.select_queue(qs,"laser")[0],"Laser")
        self.assertEqual(lan.select_queue(qs[:1]),qs[0])
        for candidates, name in [(qs,None),(qs,"missing"),([],None)]:
            with self.assertRaises(RuntimeError):
                lan.select_queue(candidates,name)

    def test_private_network(self):
        for ip,accepted in [("192.168.1.5",True),("203.0.113.8",False),("100.64.1.4",False)]:
            with patch.object(lan.subprocess,'check_output',return_value=lan.json.dumps(dict(IPAddress=ip,PrefixLength=24)).encode()):
                if accepted:
                    self.assertEqual(str(lan.network().ip),ip)
                else:
                    with self.assertRaises(RuntimeError):
                        lan.network()

    def test_peer(self):
        with lan.server(ipaddress.ip_interface("127.0.0.1/32"),"Queue",0) as srv:
            self.assertTrue(srv.verify_request(Mock(),("127.0.0.1",1)))
            self.assertFalse(srv.verify_request(Mock(),("127.0.0.2",1)))

    def test_discovery(self):
        with patch('discovery.Publisher.start'), patch.object(lan.ipp,'is_color_printer',return_value=False), patch.object(lan.ipp.socket,'gethostname',return_value='demo'):
            ad=lan.ipp.MDNSAdvertiser('Printer', ipaddress.ip_interface('192.168.1.5/24'),631)
            ad.register()
            records=DNSRecord.parse(ad.publisher.packet()).rr
            self.assertEqual([str(r.rname) for r in records[:2]],[IPP,UNIVERSAL])
            self.assertEqual(records[2].rdata.port,631)
            self.assertIn(b'Color=F',records[3].rdata.data)
            self.assertIn(b'rp=ipp/print',records[3].rdata.data)
            self.assertFalse(any(b'EPSON' in t for t in records[3].rdata.data))

if __name__=="__main__":
    unittest.main()
