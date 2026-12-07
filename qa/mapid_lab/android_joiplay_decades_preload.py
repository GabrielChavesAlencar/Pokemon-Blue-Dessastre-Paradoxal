"""Exact source-owned Decades 3.0.8 JoiPlay startup file, not a new plugin."""
import hashlib

PATH="preload.rb"
SOURCE_REVISION="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
GIT_BLOB="72d28e2c5fe47872a0bc7032764aaf9bd6e88251"
PRELOAD="module Input\n  module Controller\n    def self.connected?\n      false\n    end\n\n    def self.name\n      \"\"\n    end\n\n    def self.power_level\n      :UNKNOWN\n    end\n\n    def self.axes_left\n      [0.0, 0.0]\n    end\n\n    def self.axes_right\n      [0.0, 0.0]\n    end\n\n    def self.axes_trigger\n      [0.0, 0.0]\n    end\n\n    def self.raw_button_states\n      []\n    end\n\n    def self.raw_axes\n      []\n    end\n\n    def self.pressex?(button)\n      false\n    end\n\n    def self.triggerex?(button)\n      false\n    end\n\n    def self.repeatex?(button)\n      false\n    end\n\n    def self.releaseex?(button)\n      false\n    end\n\n    def self.repeatcount(button)\n      0\n    end\n\n    def self.timeex?(button)\n      0.0\n    end\n  end\nend\n".encode("ascii")


def verify(raw):
    if type(raw) is not bytes or raw!=PRELOAD or len(raw)!=719:
        raise ValueError("unexpected Decades JoiPlay preload")
    if hashlib.sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest()!=GIT_BLOB:
        raise ValueError("Decades JoiPlay preload blob does not match")


verify(PRELOAD)
RECORD={"size":len(PRELOAD),"sha256":hashlib.sha256(PRELOAD).hexdigest()}
