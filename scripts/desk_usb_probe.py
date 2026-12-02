#!/usr/bin/env python3
"""Read-only Linux USB smoke test; Python standard library, no GUI or motion commands."""
import argparse,array,fcntl,json,os,select,termios,time,tty
from desk_usb_protocol import Command,Decoder,Result,request

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('device',help='e.g. /dev/ttyACM0; close other serial clients first')
    args=parser.parse_args()
    fd=os.open(args.device,os.O_RDWR|os.O_NOCTTY|os.O_NONBLOCK)
    try:
        tty.setraw(fd)
        fcntl.ioctl(fd,termios.TIOCMBIS,array.array('i',[termios.TIOCM_DTR]))
        time.sleep(.1)
        termios.tcflush(fd,termios.TCIFLUSH)
        os.write(fd,request(Command.STATUS,1))
        deadline=time.monotonic()+2;decoder=Decoder()
        while time.monotonic()<deadline:
            if select.select([fd],[],[],max(0,deadline-time.monotonic()))[0]:
                for reply in decoder.feed(os.read(fd,4096)):
                    if reply.sequence!=1 or reply.command!=Command.STATUS:continue
                    if reply.result!=Result.OK:raise RuntimeError(reply.result.name)
                    print(json.dumps({'protocol':1,'height_cm':None if reply.height_centi_cm is None else reply.height_centi_cm/100,
                        'current_mA':reply.current_ma,'state':reply.data[28],'fault':reply.data[29],
                        'limits':reply.data[32],'mode':'timed' if reply.data[46] else 'encoder',
                        'remote_available':bool(reply.flags&1),'settings_dirty':bool(reply.flags&32)},indent=2))
                    return
        raise TimeoutError('No DT v1 response; check port, firmware and DTR')
    finally:os.close(fd)

if __name__=='__main__':main()
