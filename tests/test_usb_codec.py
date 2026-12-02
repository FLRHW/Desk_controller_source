"""Contract vectors and stream parsing for the GUI's dependency-free protocol codec."""
import importlib.util
from pathlib import Path
import sys
spec=importlib.util.spec_from_file_location('desk_usb_protocol',Path(__file__).resolve().parents[1]/'scripts/desk_usb_protocol.py')
p=importlib.util.module_from_spec(spec);sys.modules[spec.name]=p;spec.loader.exec_module(p)
assert p.crc8(b'123456789')==0xf4
raw=p.request(p.Command.TARGET,0x1234,105,0x5678)
assert len(raw)==16 and raw[:6]==b'TD\x01\x06\x34\x12'
assert raw[6:14]==b'\x69\x00\x00\x00\x78\x56\x00\x00'
reply=bytearray(64);reply[:4]=b'DT\x01\x86';reply[4:6]=raw[4:6];reply[7]=4
reply[12:16]=(10500).to_bytes(4,'little');reply[16:20]=b'\xff'*4;reply[63]=p.crc8(reply[:63])
r=p.decode(reply);assert r.height_centi_cm==10500 and r.current_ma is None and r.sequence==0x1234
bad=bytearray(reply);bad[20]^=1
dec=p.Decoder();assert dec.feed(b'noise'+bad+reply[:17])==[]
assert dec.feed(reply[17:]+reply)==[r,r]
print('PASS: DT v1 CRC, exact request wire layout, status sentinels, fragmented/coalesced reply resynchronization')
