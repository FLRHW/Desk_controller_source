"""Dependency-free DT v1 codec for the future desk GUI; no device I/O or motion on import."""
from dataclasses import dataclass
from enum import IntEnum
import struct

class Command(IntEnum):
    STATUS=0
    FIELD=1
    ACQUIRE=2
    KEEPALIVE=3
    JOG=4
    PRESET=5
    TARGET=6
    STOP=7
    RESET=8

class Result(IntEnum):
    OK=0
    BAD_COMMAND=1
    BUSY=2
    SESSION=3
    SEQUENCE=4
    RANGE=5
    NOT_READY=6
    SAVE_FAILED=7
    RESET_WAIT=8

def crc8(data):
    """CRC-8/SMBUS:poly07, init00, no reflection/final XOR."""
    crc=0
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc=((crc<<1) ^ (7 if crc&128 else 0)) & 255
    return crc

def request(command,sequence=0,argument=0,session=0):
    data=struct.pack('<2sBBHIIB',b'TD',1,int(command),sequence,argument,session,0)
    return data+bytes([crc8(data)])

@dataclass(frozen=True)
class Reply:
    data:bytes
    @property
    def command(self):return self.data[3]&127
    @property
    def sequence(self):return struct.unpack_from('<H',self.data,4)[0]
    @property
    def result(self):return Result(self.data[6])
    @property
    def flags(self):return self.data[7]
    @property
    def session(self):return struct.unpack_from('<H',self.data,34)[0]
    @property
    def height_centi_cm(self):
        value=struct.unpack_from('<i',self.data,12)[0]
        return value if self.flags&4 else None
    @property
    def current_ma(self):
        value=struct.unpack_from('<I',self.data,16)[0]
        return None if value==0xffffffff else value
    @property
    def field_value(self):return struct.unpack_from('<I',self.data,48)[0]

def decode(data):
    if len(data)!=64 or data[:3]!=b'DT\x01' or not data[3]&128 or crc8(data[:63])!=data[63]:
        raise ValueError('Invalid DT v1 reply')
    return Reply(bytes(data))

class Decoder:
    """USB CDC is a stream:accept partial/coalesced reads and resynchronize after noise."""
    def __init__(self):self.buffer=bytearray()
    def feed(self,data):
        self.buffer.extend(data)
        replies=[]
        while len(self.buffer)>=64:
            try:reply=decode(self.buffer[:64])
            except ValueError:del self.buffer[0]
            else:replies.append(reply);del self.buffer[:64]
        return replies
