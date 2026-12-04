"""Lightweight contract checks; synthetic art/table fixture, never Game.exe."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import galar_postwick_pilot as pilot


class Postwick(unittest.TestCase):
    def setUp(self):
        self.l = json.loads((pilot.HERE / "galar_postwick_layout.json").read_bytes())
        self.w, self.h, self.cells, self.anchors, self.caps = pilot.terrain(self.l)
        self.flags = [0] * 4500
        for t in {*pilot.PERIMETER_TILES, *pilot.FACADE.values()} - {1954, 1993}:
            self.flags[t] = 15
        for first in (1920, 1960):
            self.flags[first:first+5] = [0] * 5

    def test_connected_terrain_and_closed_edges(self):
        walk = pilot.dry_cells(self.w, self.h, self.cells, self.flags)
        self.assertEqual(len(walk), 564)
        self.assertTrue(set(self.anchors.values()) <= walk)
        self.assertEqual(pilot.reachable(self.anchors["spawn"], walk), walk)
        self.assertFalse(set(self.caps.values()) & walk)
        self.assertEqual(len(set(self.cells)-{0}), 69)

    def test_native_shape_has_no_active_story_or_warps(self):
        raw = pilot.map_bytes(self.w, self.h, self.cells, 1)
        self.assertEqual(sha256(raw).hexdigest(),
                         "4174c61e57d78063fa3f07067cae33b3b8035440c4c3a98c6e45be4cefe9fbf6")
        m = pilot.loads(raw)
        self.assertEqual(m.name, "RPG::Map")
        self.assertEqual((m.attrs["@width"], m.attrs["@height"], m.attrs["@tileset_id"]), (36, 26, 1))
        self.assertEqual(pilot.table_values(m.attrs["@data"]), ((3, 36, 26, 3), tuple(self.cells)))
        self.assertEqual(m.attrs["@events"], {})
        self.assertEqual(m.attrs["@encounter_list"], [])
        self.assertFalse(m.attrs["@autoplay_bgm"] or m.attrs["@autoplay_bgs"])

    def test_bad_edge_and_wrong_registry_fail_closed(self):
        l = deepcopy(self.l)
        l["rows"][0] = l["rows"][0][:25] + "P" + l["rows"][0][26:]
        with self.assertRaisesRegex(ValueError, "unsealed map edge"):
            pilot.terrain(l)
        reg = json.loads((pilot.HERE / "extended_registry.json").read_bytes())
        cand = json.loads((pilot.HERE / "galar_lab_candidate.json").read_bytes())
        pilot.validate_id(reg, cand)
        reg["maps"]["another-map"] = {"id": 7000}
        with self.assertRaisesRegex(ValueError, "exclusive reserved"):
            pilot.validate_id(reg, cand)

    def write_fixture(self, g):
        (g / "Data").mkdir(parents=True)
        (g / "Graphics/Tilesets").mkdir(parents=True)
        def table(c):
            n = len(c)
            return pilot.RubyData("Table", struct.pack("<5I", 1, n, 1, 1, n) + struct.pack(f"<{n}H", *c))
        sources = dict(passages=table(self.flags), priorities=table([0]*4500), terrain_tags=table([0]*4500))
        (g / "Data/Tilesets.rxdata").write_bytes(pilot.serialize([None, pilot.obj(
            "RPG::Tileset", id=1, tileset_name=b"FRLG_Preview_Outside", **sources
        )]))
        (g / "Data/Map276.rxdata").write_bytes(pilot.map_bytes(self.w, self.h, self.cells, 1))
        infos = pilot.serialize({276: pilot.obj("RPG::MapInfo", name=b"Synthetic Pallet")})
        (g / "Data/MapInfos.rxdata").write_bytes(infos)
        png = b"\x89PNG\r\n\x1a\n" + bytes(4) + b"IHDR" + struct.pack(">II", 256, 16064)
        (g / "Graphics/Tilesets/FRLG_Preview_Outside.png").write_bytes(png)
        return {"PNG_SIZE": len(png), "PNG_SHA": sha256(png).hexdigest(),
                "TABLE_SHA": {"@"+k: sha256(v.data).hexdigest() for k,v in sources.items()}}

    def test_scratch_only_no_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            g, out = root / "game", root / "out"
            pins = self.write_fixture(g)
            before = {x.relative_to(g): x.read_bytes() for x in g.rglob("*") if x.is_file()}
            with patch.multiple(pilot, **pins):
                with self.assertRaisesRegex(ValueError, "outside the installed game"):
                    pilot.stage(g, g / "scratch", self.l)
                r = pilot.stage(g, out, self.l)
                self.assertEqual(r["walkable_static_cells"], 564)
                self.assertEqual(r["state"], "scratch_authored_terrain_not_native_tested_not_integrated")
                self.assertEqual(set(x.name for x in out.iterdir()), {"Map7000.rxdata", "postwick-receipt.json"})
                self.assertEqual(r["map_sha256"], sha256((out / "Map7000.rxdata").read_bytes()).hexdigest())
                self.assertEqual(before, {x.relative_to(g): x.read_bytes() for x in g.rglob("*") if x.is_file()})
                with self.assertRaisesRegex(ValueError, "choose a new scratch directory"):
                    pilot.stage(g, out, self.l)
                clash = g / "Data" / "Map07000.RXDATA"
                clash.touch()
                target = root / "clash"
                with self.assertRaisesRegex(ValueError, "already exists"):
                    pilot.stage(g, target, self.l)
                self.assertFalse(target.exists())
                clash.unlink()
                (g / "Graphics/Tilesets/FRLG_Preview_Outside.png").write_bytes(b"not Kanto")
                with self.assertRaisesRegex(ValueError, "differs from the authenticated Kanto sheet"):
                    pilot.stage(g, target, self.l)
                self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
