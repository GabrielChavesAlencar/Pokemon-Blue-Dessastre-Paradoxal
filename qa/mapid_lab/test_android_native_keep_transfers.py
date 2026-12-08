"""Native Ruby condition on the exact Decades compiler; no game is launched."""
import hashlib
import os
import shutil
import subprocess
import unittest
from pathlib import Path

from qa.mapid_lab.android_integrated_compile_receipt import record
from qa.mapid_lab.android_integrated_script_bridge import entries
from qa.mapid_lab.android_native_keep_transfers import (
    ANCHOR, MARKER, SECTION, checked_ledger, patch_event_section, verify_transfer_pair,
)

OBS = Path(__file__).with_name("android_poco_native_transfer_observation.json").read_bytes()


class TransferGuardTest(unittest.TestCase):
    def test_observation_is_strict(self):
        self.assertEqual(len(checked_ledger(OBS)), 164)
        with self.assertRaisesRegex(ValueError, "digest differs"):
            checked_ledger(OBS.replace(b"2997", b"2998", 1))
        with self.assertRaisesRegex(ValueError, "unknown upstream"):
            patch_event_section(ANCHOR, OBS)

    def test_recovery_needs_exact_private_and_public_bytes(self):
        old, new = b"authored map", b"native map"
        pair = dict(before=record(old), after=record(new))
        verify_transfer_pair("Data/Map074.rxdata", pair, record(old), old, new)
        for bad in ((record(new), old, new), (record(old), new, new),
                    (record(old), old, b"native maP")):
            with self.assertRaisesRegex(ValueError, "unknown authored"):
                verify_transfer_pair("Data/Map074.rxdata", pair, *bad)

    def test_production_ruby_branch(self):
        source = os.environ.get("BLUE_DECADES_SCRIPTS")
        if not source:
            self.skipTest("native stock archive not requested")
        native = Path(source).read_bytes()
        git_blob = hashlib.sha1(f"blob {len(native)}".encode() + b"\x00" + native).hexdigest()
        self.assertEqual(git_blob, "0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35")
        raw, = [body for _, name, body in entries(native) if name == SECTION]
        patched = patch_event_section(raw, OBS)
        ruby = shutil.which("ruby")
        self.assertIsNotNone(ruby)
        subprocess.run([ruby, "-c"], input=patched, check=True)
        start = patched.index(MARKER) - 12
        end = patched.index(b"# Play SE", start) + len(b"# Play SE")
        guard = patched[start:end]
        script = b"""Cmd = Struct.new(:code)
def expansion(_mapID, i, codes)
  list = codes.map { |code| Cmd.new(code) }
""" + guard + b"""
    return true
  end
  false
end
raise "authored page rewritten" if expansion(74,0,[201,0])
raise "ordinary page skipped" unless expansion(1,0,[201,0])
raise "common event skipped" unless expansion(0,0,[201,0])
raise "authored SE skipped" unless expansion(74,1,[250,201,0])
raise "wrong iterator behavior" if expansion(74,2,[101,201,0])
puts "MAPID_ANDROID_AUTHORED_TRANSFER_GUARD_OK"
"""
        subprocess.run([ruby], input=script, check=True)


if __name__ == "__main__":
    unittest.main()
