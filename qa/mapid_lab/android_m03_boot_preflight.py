"""Verify an early, read-only m03 boot guard; no game or exports."""
import re
import subprocess
import sys
from pathlib import Path
import zlib

from android_m03_inert_observer_assembly import rows_
from windows_boot import RubyString, SCRIPT_SHA, dump, need
from compose_android_m03_boot_probe import sha256


def guarded_probe(stock, helper, nonce):
    need(sha256(stock) == SCRIPT_SHA and re.fullmatch(r"[0-9a-f]{24}", nonce), "bad probe input")
    rows = rows_(stock)
    label = b"Blue M03 Read Only Boot Preflight"
    need(all(row[1] != label for row in rows), "probe already present")
    # Absolute path is assembler-owned; no reliance on Dir.pwd or System.data_directory.
    source = helper + f'''
begin
  BlueM03ExplicitSaveRoot.slot!("/storage/emulated/0/Download/BlueMapIDM03-{nonce}", "{nonce}", mode: :new)
rescue BlueM03ExplicitSaveRoot::Refused
  warn "MAPID_M03_REAL_PATH_REFUSED"
  exit(42)
end
puts "MAPID_M03_REAL_PATH_OK"
exit(0)
'''.encode("ascii")
    guard_id = max(row[0] for row in rows) + 1
    packed = b"\x04\x08" + dump([[guard_id, RubyString(label), RubyString(zlib.compress(source))]] + rows)
    decoded = rows_(packed)
    need(decoded[1:] == rows and zlib.decompress(decoded[0][2]) == source,
         "stock scripts changed behind the probe")
    subprocess.run(["ruby", "-c"], input=source, stdout=subprocess.DEVNULL, check=True)
    test = subprocess.run(["ruby"], input=source, capture_output=True)
    need(test.returncode == 42 and test.stderr.strip() == b"MAPID_M03_REAL_PATH_REFUSED"
         and not test.stdout, "missing profile must fail before stock execution")
    return packed


if __name__ == "__main__":
    stock = Path(sys.argv[1]).read_bytes()
    helper = Path(__file__).with_name("android_m03_explicit_save_root.rb").read_bytes()
    guarded_probe(stock, helper, "ac" * 12)
    print("MAPID_M03_BOOT_PREFLIGHT_GUARD_OK first_script=true writes=0 absent_profile=refused native=false")
