import hashlib
import sys
from pathlib import Path
import unittest
import zlib

from qa.mapid_lab.android_integrated_script_bridge import convert, entries, PHYSICAL_BOOT
from scripts.android.early_input import EARLY_BOOTSTRAP
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

PIN = "45a274306e513d760670d6b01803d9b12d797ce97efb388bbde6f73c18a52bda"
DONOR = sys.argv.pop() if len(sys.argv) == 2 else None


def serialized(rows):
    return b"\x04\x08" + dump(rows)


class IntegratedBridge(unittest.TestCase):
    def setUp(self):
        self.raw = Path(DONOR).read_bytes()
        self.assertEqual(PIN, hashlib.sha256(self.raw).hexdigest())
        self.rows = Marshal(self.raw).read()

    def main(self):
        return next(row for row in self.rows if bytes(row[1]) == b"Main")

    def mark(self):
        row = self.main()
        src = zlib.decompress(bytes(row[2]))
        self.assertEqual(src.count(b"    Game.set_up_system"), 1)
        self.assertNotIn(PHYSICAL_BOOT, src)
        # Emulate the exact provider marker on the real stock archive, not a
        # compiled five-region archive. Never execute the Ruby in this check.
        row[2] = RubyString(zlib.compress(src.replace(
            b"    Game.set_up_system",
            b'    Game.set_up_system\n    load "Data/blue-mapid-hoenn-physical-provider.rb"\n    ' + PHYSICAL_BOOT)))

    def test_stock_is_not_integrated(self):
        with self.assertRaisesRegex(ValueError, "not an integrated"):
            convert(self.raw)

    def test_marker_without_provider_refused(self):
        row = self.main()
        row[2] = RubyString(zlib.compress(zlib.decompress(bytes(row[2])) + b"\n" + PHYSICAL_BOOT))
        with self.assertRaisesRegex(ValueError, "provider"):
            convert(serialized(self.rows))

    def test_leaves_others_and_is_idempotent(self):
        self.mark()
        before = serialized(self.rows)
        after = convert(before)
        self.assertEqual(after, convert(after))
        a, b = entries(before), entries(after)
        self.assertEqual([(i, n) for i, n, _ in a], [(i, n) for i, n, _ in b])
        self.assertEqual([x[1] for x, y in zip(a, b) if x != y], [b"Input"])
        self.assertTrue(next(row[2] for row in b if row[1] == b"Input").startswith(EARLY_BOOTSTRAP.encode()))

    def test_duplicate_input_refused(self):
        self.mark()
        self.rows.append(next(row for row in self.rows if bytes(row[1]) == b"Input"))
        with self.assertRaisesRegex(ValueError, "exactly one"):
            convert(serialized(self.rows))


if __name__ == "__main__":
    unittest.main()
