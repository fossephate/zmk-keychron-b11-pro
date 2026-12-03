#!/usr/bin/env python3
"""macOS front end for b11_dfu.py: same protocol and commands, HID access through hidapi.

  python b11-pro/b11_dfu_mac.py query
  python b11-pro/b11_dfu_mac.py send FILE            dry run: image goes to the temp slot only
  python b11-pro/b11_dfu_mac.py send FILE --switch   install and reset (point of no return)

Needs the hidapi Python package (pip install hidapi). The keyboard must be on the cable with the slider on USB.
"""
import os
import sys

import hid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b11_dfu as base  # noqa: E402

VID, PID, USAGE_PAGE = 0x3434, 0x07B0, 0x8C


class MacDev(base.Dev):
    def __init__(self):
        infos = [i for i in hid.enumerate(VID, PID) if i["usage_page"] == USAGE_PAGE]
        if not infos:
            sys.exit("DFU interface (usage page 0x8c) of 3434:07b0 not found: is the cable in and the slider on USB?")
        self.path = infos[0]["path"].decode(errors="replace")
        self.h = hid.device()
        self.h.open_path(infos[0]["path"])

    def drain(self):
        self.h.set_nonblocking(1)
        while self.h.read(64):
            pass
        self.h.set_nonblocking(0)

    def send(self, f):
        if self.h.write(bytes([base.REPORT_ID]) + f) < 0:
            sys.exit("HID write failed: " + str(self.h.error()))

    def recv(self, timeout, single=False):
        out = []
        while True:
            r = bytes(self.h.read(64, max(1, int(timeout * 1000))))
            if not r:
                break
            out.append(r[1:] if r[:1] == b"\xb1" else r)
            if single:
                break
            timeout = 0.15
        return out


base.Dev = MacDev

if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["query"]:
        base.query()
    elif a[:1] == ["send"] and len(a) >= 2:
        base.send(a[1], "--switch" in a[2:])
    else:
        sys.exit(__doc__)
