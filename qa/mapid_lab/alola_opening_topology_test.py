"""Controls around the compile-only three-map union."""
import json
import unittest

import alola_opening_topology as t
from server.ruby_marshal import RubyObject


def index(order, name=b"Fixture"):
    return RubyObject("RPG::MapInfo",{"@name":name,"@parent_id":0,"@order":order,
                                    "@expanded":False,"@scroll_x":0,"@scroll_y":0})


class TopologyTest(unittest.TestCase):
    def setUp(self):
        self.plan=json.loads((t.iki.HERE/"alola_opening_topology.json").read_text(encoding="utf8"))
        self.diagrams,self.donor=t.routes()

    def test_only_three_terrain_ids_six_sealed_edges(self):
        self.assertEqual(self.donor,276)
        self.assertEqual(t.verify(self.plan,self.diagrams),6)

    def test_dont_assign_ruins_instead_of_bridge(self):
        self.plan["unresolved"][1]["destination"]="alola:usum:ruins_of_conflict"
        with self.assertRaisesRegex(ValueError,"Ruins"):
            t.verify(self.plan,self.diagrams)

    def test_negative_open_gate_and_overlap(self):
        self.diagrams[6028][2].remove((13,0))
        with self.assertRaisesRegex(ValueError,"open"):
            t.verify(self.plan,self.diagrams)
        with self.assertRaisesRegex(ValueError,"occupied"):
            t.ensure_available({},{'mAP6010.RXDATa'})
        with self.assertRaisesRegex(ValueError,"occupied"):
            t.ensure_available({6028:index(2)},[])

    def test_preserve_stock_and_append_unique_orders(self):
        source={276:index(9)}
        merged=dict(source)
        for i,mid in enumerate(t.IDS,10):
            raw={**source,mid:index(10)}
            t.merge_record(source,merged,raw,mid)
            self.assertEqual(merged[mid].attrs["@order"],i)
            self.assertEqual(raw[mid].attrs["@order"],10)
        self.assertEqual(source[276],merged[276])
        self.assertEqual(set(merged),{276,6000,6010,6028})

    def test_existing_record_modified_no_merge(self):
        source={276:index(5)}
        merged=dict(source)
        rogue={276:index(5,b"Changed upstream"),6000:index(6)}
        with self.assertRaisesRegex(ValueError,"changed the upstream"):
            t.merge_record(source,merged,rogue,6000)
        self.assertEqual(set(merged),{276})


if __name__ == "__main__":
    unittest.main()
