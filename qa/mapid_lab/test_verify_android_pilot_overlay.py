import struct
import tempfile
import unittest
from pathlib import Path

from verify_android_pilot_overlay import IDS, RubyData, RubyObject, digest, verify
from server.ruby_marshal import integer


def symbol(s):
    return b":" + integer(len(s.encode())) + s.encode()


def encode(v):
    if isinstance(v, bool):
        return b"T" if v else b"F"
    if isinstance(v, int):
        return b"i" + integer(v)
    if isinstance(v, str):
        raw = v.encode()
        return b'"' + integer(len(raw)) + raw
    if isinstance(v, dict):
        return b"{" + integer(len(v)) + b"".join(encode(k) + encode(val) for k, val in v.items())
    if isinstance(v, list):
        return b"[" + integer(len(v)) + b"".join(map(encode, v))
    if isinstance(v, RubyData):
        return b"u" + symbol(v.name) + integer(len(v.data)) + v.data
    if isinstance(v, RubyObject):
        return (b"o" + symbol(v.name) + integer(len(v.attrs)) +
                b"".join(symbol(k) + encode(val) for k, val in v.attrs.items()))
    raise TypeError(type(v))


def obj(t, **attrs):
    return RubyObject(t, {"@" + k: v for k, v in attrs.items()})


def dump(p, value):
    p.write_bytes(b"\x04\x08" + encode(value))


class PilotOverlayTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.stock, self.overlay = (Path(scratch.name) / part for part in ("stock", "overlay"))
        self.base, self.out = (p / "Data" for p in (self.stock, self.overlay))
        for path in (self.base, self.out):
            path.mkdir(parents=True)
        self.stock_index = {1: obj("RPG::MapInfo", name="Untouched", parent_id=0)}
        self.write_base()
        self.index = dict(self.stock_index)
        for i, n in enumerate(IDS):
            self.index[n] = obj("RPG::MapInfo", name=f"Test {n}", parent_id=0 if i == 0 else 999)
            links = {3: (5, 5, 123, ["A", 0])}
            if i:
                links[2] = (2, 6, 201, [0, IDS[i-1], 11, 6, 4, 0])
            if i + 1 < len(IDS):
                links[1] = (12, 6, 201, [0, IDS[i+1], 3, 6, 6, 0])
            events = {
                k: obj("RPG::Event", id=k, x=x, y=y, pages=[obj(
                    "RPG::Event::Page", trigger=0,
                    graphic=obj("RPG::Event::Page::Graphic", character_name="Object_Cut"),
                    list=[obj("RPG::EventCommand", code=code, indent=0, parameters=args),
                          obj("RPG::EventCommand", code=0, indent=0, parameters=[])])])
                for k, (x, y, code, args) in links.items()
            }
            dump(self.out / f"Map{n}.rxdata", obj(
                "RPG::Map", width=16, height=12, tileset_id=27, events=events,
                encounter_list=[], autoplay_bgm=False, autoplay_bgs=False,
                data=RubyData("Table", struct.pack("<5I", 3, 16, 12, 3, 576) +
                              struct.pack("<H", 384)*192 + bytes(768))))
        self.write_index()

    def write_base(self):
        path = self.base / "MapInfos.rxdata"
        dump(path, self.stock_index)
        self.pin = digest(path.read_bytes())
        for n in self.stock_index:
            (self.base / f"Map{n:03d}.rxdata").write_bytes(b"untouched stock payload")

    def write_index(self):
        dump(self.out / "MapInfos.rxdata", self.index)

    def check(self):
        return verify(self.stock, self.overlay, self.pin)

    def test_valid_does_not_write_or_claim_native(self):
        paths = list(self.base.iterdir()) + list(self.out.iterdir())
        snapshot = [p.read_bytes() for p in paths]
        report = self.check()
        self.assertFalse(report["joiPlayNative"])
        self.assertEqual((report["map_count"], report["transfer_count"]), (7, 12))
        self.assertEqual([p.read_bytes() for p in paths], snapshot)

    def test_collision_even_if_both_stock_inventories_agree(self):
        self.stock_index[10000] = obj("RPG::MapInfo", name="Already occupied", parent_id=0)
        self.write_base()
        with self.assertRaisesRegex(ValueError, "overlaps"):
            self.check()

    def test_stock_index_digest_refused(self):
        self.pin = "0" * 64
        with self.assertRaisesRegex(ValueError, "digest"):
            self.check()

    def test_stock_row_mutation(self):
        self.index[1] = obj("RPG::MapInfo", name="Substitution", parent_id=0)
        self.write_index()
        with self.assertRaisesRegex(ValueError, "stock index entry changed"):
            self.check()

    def test_alias_and_missing_canonical_in_overlay(self):
        (self.out / "Map1000.rxdata").rename(self.out / "Map01000.rxdata")
        with self.assertRaisesRegex(ValueError, "unexpected overlay files"):
            self.check()

    def test_linked_file_with_matching_name(self):
        p = self.out / "Map10000.rxdata"
        data = p.read_bytes()
        target = self.overlay / "somewhere.rxdata"
        target.write_bytes(data)
        p.unlink()
        p.symlink_to(target)
        with self.assertRaisesRegex(ValueError, "not a plain input"):
            self.check()

    def test_switch_identifier_is_not_interchangeable(self):
        p = self.out / "Map10000.rxdata"
        raw = p.read_bytes()
        self.assertIn(b'"\x06A', raw)
        p.write_bytes(raw.replace(b'"\x06A', b'"\x06B'))
        with self.assertRaisesRegex(ValueError, "commands changed"):
            self.check()


if __name__ == "__main__":
    unittest.main()
