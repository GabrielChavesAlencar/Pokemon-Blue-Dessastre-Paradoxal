"""Check an early Android probe that writes only its diagnostic receipt."""
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from pathlib import Path
import zlib

from android_m03_inert_observer_assembly import rows_
from windows_boot import RubyString, SCRIPT_SHA, dump, need
from compose_android_m03_boot_probe import sha256


def probe_source(helper, nonce, root):
    # Only after the ownership and empty-save checks, emit an exclusive receipt.
    return helper + f"""
begin
  root = "{root}"
  nonce = "{nonce}"
  BlueM03ExplicitSaveRoot.slot!(root, nonce, mode: :new)
  evidence = File.join(root, "M03-Evidence")
  unless File.lstat(evidence).directory? && File.realpath(evidence) == evidence
    raise BlueM03ExplicitSaveRoot::Refused
  end
  report = File.join(evidence, "ui-preflight.txt")
  File.open(report, File::WRONLY | File::CREAT | File::EXCL, 0600) do |out|
    out.write("MAPID_M03_REAL_PATH_OK\\nnonce=#{{nonce}}\\nsave_writes=0\\n")
  end
rescue BlueM03ExplicitSaveRoot::Refused, SystemCallError
  warn "MAPID_M03_REAL_PATH_REFUSED"
  exit(42)
end
puts "MAPID_M03_REAL_PATH_OK"
exit(0)
""".encode("ascii")


def compose_inert_probe(stock, helper, nonce):
    need(sha256(stock) == SCRIPT_SHA and re.fullmatch(r"[0-9a-f]{24}", nonce), "bad probe input")
    rows = rows_(stock)
    label = b"Blue M03 Read Only Boot Preflight"
    need(all(row[1] != label for row in rows), "probe already present")
    # Absolute path is assembler-owned; no reliance on Dir.pwd or System.data_directory.
    source = probe_source(helper, nonce, "/storage/emulated/0/Download/BlueMapIDM03-" + nonce)
    guard_id = max(row[0] for row in rows) + 1
    packed = b"\x04\x08" + dump([[guard_id, RubyString(label), RubyString(zlib.compress(source))]] + rows)
    decoded = rows_(packed)
    need(decoded[1:] == rows and zlib.decompress(decoded[0][2]) == source,
         "stock scripts changed behind the probe")
    return packed, source


def guarded_probe(stock, helper, nonce):
    packed, source = compose_inert_probe(stock, helper, nonce)
    subprocess.run(["ruby", "-c"], input=source, stdout=subprocess.DEVNULL, check=True)
    test = subprocess.run(["ruby"], input=source, capture_output=True)
    need(test.returncode == 42 and test.stderr.strip() == b"MAPID_M03_REAL_PATH_REFUSED"
         and not test.stdout, "missing profile must fail before stock execution")
    return packed


if __name__ == "__main__":
    stock = Path(sys.argv[1]).read_bytes()
    helper = Path(__file__).with_name("android_m03_explicit_save_root.rb").read_bytes()
    nonce = "ac" * 12
    guarded_probe(stock, helper, nonce)
    with TemporaryDirectory() as work:
        root = Path(work).resolve() / ("BlueMapIDM03-" + nonce)
        root.mkdir()
        for d in ("M03-Synthetic-Saves", "M03-Evidence"):
            (root / d).mkdir()
        (root / "m03-profile-owner").write_text(nonce + "\n", encoding="ascii")
        src = probe_source(helper, nonce, str(root))
        report = root / "M03-Evidence/ui-preflight.txt"
        subprocess.run(["ruby"], input=src, check=True, capture_output=True)
        expected = f"MAPID_M03_REAL_PATH_OK\nnonce={nonce}\nsave_writes=0\n"
        need(report.read_text(encoding="ascii") == expected and
             not list((root / "M03-Synthetic-Saves").iterdir()), "wrong report or save touched")
        second = subprocess.run(["ruby"], input=src, capture_output=True)
        need(second.returncode == 42 and report.read_text(encoding="ascii") == expected,
             "preexisting evidence was overwritten")
    print("MAPID_M03_BOOT_REPORT_GUARD_OK exclusive=1 nonce=bound save_writes=0 native=false")
