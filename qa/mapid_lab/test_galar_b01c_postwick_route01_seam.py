"""Prove exact detached byte changes; no native crossing or installed game writes."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import struct
import unittest
from unittest.mock import patch

import galar_b01c_postwick_route01_seam as g


class Detached(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = g.c.read_doc("galar_b01c_postwick_route01_seam.json")
        cls.layout = g.c.layouts()
        cls.maps,_ = g.c.fixtures(cls.layout)
        cls.raw = {mid:g.p.map_bytes(*cls.maps[mid][:3],1) for mid in g.IDS}

    def test_changes_only_two_owned_ground_slots(self):
        result,report = g.project(self.doc,self.layout,self.raw)
        self.assertEqual(tuple(result),g.IDS)
        self.assertEqual(report["hypothetical_waypoints"],
                         [[7000,25,1],[7000,25,0],[7011,14,25],[7011,14,24],
                          [7011,14,25],[7000,25,0],[7000,25,1]])
        self.assertEqual(report["unrelated_caps_preserved"],7)
        self.assertFalse(report["active_product_connections"] or report["windows_native"])
        for mid,expected in zip(g.IDS,([25,0],[14,25]),strict=True):
            original = g.p.loads(self.raw[mid]).attrs
            new = g.p.loads(result[mid]).attrs
            w = new["@width"]
            _,a = g.p.table_values(original["@data"])
            _,b = g.p.table_values(new["@data"])
            x,y = expected
            self.assertEqual([(i,u,v) for i,(u,v) in enumerate(zip(a,b)) if u != v],
                             [(y*w+x,808+x%2,490)])
            self.assertEqual(original["@events"],new["@events"])
            self.assertEqual(original["@encounter_list"],new["@encounter_list"])

    def test_reject_offset_forest_and_product_activation(self):
        for mutate in (
            lambda d:d["connection"].__setitem__(5,15),
            lambda d:d["endpoints"][0].__setitem__("cap",[0,18]),
            lambda d:d.__setitem__("enabled_in_product",True),
        ):
            doc = deepcopy(self.doc)
            mutate(doc)
            with self.assertRaisesRegex(ValueError,"out-of-scope"):
                g.project(doc,self.layout,self.raw)

    def test_reject_rewritten_raw_map_or_third_map(self):
        broken = dict(self.raw)
        w,h,*_ = self.maps[7000]
        cells = list(self.maps[7000][2]); cells[w+4] = g.OPEN_TILE
        broken[7000] = g.p.map_bytes(w,h,cells,1)
        with self.assertRaisesRegex(ValueError,"pristine authored source"):
            g.project(self.doc,self.layout,broken)
        with self.assertRaisesRegex(ValueError,"third map"):
            g.project(self.doc,self.layout,{**self.raw,7001:self.raw[7000]})

    def test_detached_write_only_and_occupied_graph_blocks_before_stage(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            game = root/"game"
            data = game/"Data"
            data.mkdir(parents=True)
            def table(values):
                n = len(values)
                return g.p.RubyData("Table",struct.pack("<5I",1,n,1,1,n) +
                                    struct.pack(f"<{n}H",*values))
            values = [0]*1000
            values[808:810] = [15,15]
            atlas = g.p.obj("RPG::Tileset",passages=table(values),priorities=table([0]*1000))
            (data/"Tilesets.rxdata").write_bytes(g.p.serialize([None,atlas]))
            (data/"MapInfos.rxdata").write_bytes(g.p.serialize({}))
            graph = data/"map_connections.dat"
            graph.write_bytes(g.p.serialize([]))
            old = {p:p.read_bytes() for p in data.iterdir()}
            def synthetic(mid):
                def write(_,out,doc):
                    out.mkdir()
                    (out/f"Map{mid}.rxdata").write_bytes(self.raw[mid])
                return write
            out = root/"seam"
            with patch.object(g.p,"stage",synthetic(7000)) as sample, \
                 patch.object(g.r,"stage",synthetic(7011)):
                report = g.stage(game,out)
                self.assertEqual(report["marker"],g.MARKER)
                self.assertEqual({p.name for p in out.iterdir()},
                                 {"Map7000.rxdata","Map7011.rxdata","PROPOSED_POSTWICK_R01_CONNECTION.txt","seam-receipt.json"})
                self.assertEqual((out/"PROPOSED_POSTWICK_R01_CONNECTION.txt").read_bytes(),g.LINE)
                self.assertEqual(old,{p:p.read_bytes() for p in data.iterdir()})
            graph.write_bytes(g.p.serialize([[7000,b"N",25,7011,b"S",14]]))
            with patch.object(g.p,"stage") as must_not_run:
                with self.assertRaisesRegex(ValueError,"already linked"):
                    g.stage(game,root/"conflicted")
                must_not_run.assert_not_called()
            self.assertFalse((root/"conflicted").exists())


if __name__ == "__main__":
    unittest.main()
