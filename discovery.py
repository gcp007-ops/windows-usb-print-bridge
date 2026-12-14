"""Descoberta DNS-SD IPv4 para uma fila IPP, limitada à LAN escolhida."""
import ipaddress
import socket
import threading
import time

from dnslib import A, DNSHeader, DNSRecord, PTR, QTYPE, RR, SRV, TXT

GROUP = ("224.0.0.251", 5353)
IPP = "_ipp._tcp.local."
UNIVERSAL = "_universal._sub." + IPP
ENUM = "_services._dns-sd._udp.local."

class Publisher:
    def __init__(self, addr, service, host, port, txt):
        self.addr = addr
        self.records = [
            (IPP, QTYPE.PTR, PTR(service)),
            (UNIVERSAL, QTYPE.PTR, PTR(service)),
            (service, QTYPE.SRV, SRV(0,0,port,host)),
            (service, QTYPE.TXT, TXT([f"{k}={v}".encode() for k,v in txt.items()])),
            (host, QTYPE.A, A(str(addr.ip))),
        ]
        self.names = {(name.lower(),kind) for name,kind,_ in self.records}
        self.stop = threading.Event()

    def packet(self, ttl=120, query=None, legacy=False, enum=False):
        msg = DNSRecord(DNSHeader(id=query.header.id if legacy else 0,qr=1,aa=1,rd=0,ra=0))
        if legacy:
            for q in query.questions:
                msg.add_question(q)
        records = [(ENUM,QTYPE.PTR,PTR(IPP))] if enum else self.records
        for name,kind,data in records:
            unique = kind != QTYPE.PTR and not legacy
            msg.add_answer(RR(name,kind,0x8001 if unique else 1,ttl,data))
        return msg.pack()

    def start(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
        self.sock = s
        local = socket.inet_aton(str(self.addr.ip))
        s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        s.bind(("",5353))
        s.setsockopt(socket.IPPROTO_IP,socket.IP_MULTICAST_IF,local)
        s.setsockopt(socket.IPPROTO_IP,socket.IP_MULTICAST_TTL,255)
        s.setsockopt(socket.IPPROTO_IP,socket.IP_ADD_MEMBERSHIP,socket.inet_aton(GROUP[0])+local)
        s.settimeout(.5)
        s.sendto(self.packet(),GROUP)
        self.worker=threading.Thread(target=self.listen,daemon=True)
        self.worker.start()

    def listen(self):
        announce = time.monotonic()+1
        last = 0
        while not self.stop.is_set():
            try:
                now=time.monotonic()
                if now>=announce:
                    self.sock.sendto(self.packet(),GROUP)
                    announce=now+90
                raw,peer=self.sock.recvfrom(9000)
                if ipaddress.ip_address(peer[0]) not in self.addr.network:
                    continue
                if len(raw)<12 or raw[2]&128 or int.from_bytes(raw[4:6],"big")>32:
                    continue
                try:
                    query=DNSRecord.parse(raw)
                except Exception:
                    continue
                for q in query.questions:
                    name=str(q.qname).lower()
                    enum=name==ENUM and q.qtype in (QTYPE.PTR,QTYPE.ANY)
                    if not enum and not any(name==n and q.qtype in (k,QTYPE.ANY) for n,k in self.names):
                        continue
                    legacy=peer[1]!=5353
                    if time.monotonic()-last<.04 and not legacy:
                        break
                    # Multicast answers reach all listeners sharing the mDNS port.
                    self.sock.sendto(self.packet(10 if legacy else 120,query,legacy,enum),peer if legacy else GROUP)
                    last=time.monotonic()
                    break
            except socket.timeout:
                continue
            except OSError:
                self.stop.wait(.5)

    def close(self):
        self.stop.set()
        if hasattr(self,'worker'):
            self.worker.join(2)
            try:
                self.sock.sendto(self.packet(0),GROUP)
            except OSError:
                pass
        if hasattr(self,'sock'):
            self.sock.close()
