"""Android-only early analog compatibility for JoiPlay's partial Controller API."""
import zlib

from scripts.android.early_input import EARLY_BOOTSTRAP, verify
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump
from qa.mapid_lab.android_integrated_script_bridge import entries

MARKER=b"# BLUE_JOIPLAY_NEUTRAL_MISSING_ANALOG_V1"
FIX=MARKER+b"""
if File.file?('Data/blue-mobile.txt') && defined?(Input::Controller)
  [:axes_left, :axes_right, :axes_trigger].each do |axis|
    controller = Input::Controller
    controller.define_singleton_method(axis) { [0, 0] } unless controller.respond_to?(axis)
  end
end
"""


def patch_archive(raw):
    verify(raw)
    reader=Marshal(raw)
    rows=reader.read()
    inputs=[row for row in rows if row[1]==b"Input"]
    if reader.i!=len(raw) or len(inputs)!=1:
        raise ValueError("missing exact Input archive for Android analog compatibility")
    data=zlib.decompress(inputs[0][2])
    early=EARLY_BOOTSTRAP.encode("ascii")
    if data.startswith(early+FIX) and data.count(MARKER)==1:
        return raw
    if not data.startswith(early) or MARKER in data:
        raise ValueError("unexpected existing Android analog compatibility")
    inputs[0][2]=RubyString(zlib.compress(early+FIX+data[len(early):]))
    out=b"\x04\x08"+dump(rows)
    lhs,rhs=entries(raw),entries(out)
    if len(lhs)!=len(rhs) or [a[1] for a,b in zip(lhs,rhs) if a!=b]!=[b"Input"]:
        raise ValueError("analog compatibility changed a non-Input script")
    verify(out)
    return out
