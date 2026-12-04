import json
import unittest

from un02_route2_preflight import CANDIDATE, N, PASS, ROOT, STARTERS, boundary, donor_names

class Route2BoundaryTest(unittest.TestCase):
    def with_change(self,path,change):
        def read(name):
            raw=(ROOT/name).read_bytes()
            if name==path:
                d=json.loads(raw)
                change(d)
                return json.dumps(d).encode()
            return raw
        return read

    def test_existing_north_border_stays_closed(self):
        r=boundary()
        self.assertEqual(r["accumula_north_closed_tiles"],32)
        self.assertFalse(r["route_2_mounted"])
        self.assertIsNone(r["source_map_id"])

    def test_missing_n_win_requirement_fails(self):
        def change(d):
            next(e for e in d["events"] if e["key"]==N)["battle_policy"]="ADVANCE_ON_LOSS"
        with self.assertRaisesRegex(ValueError,"post-N"):
            boundary(self.with_change(STARTERS,change))

    def test_passage_cannot_claim_unverified_coordinate(self):
        def change(d):
            next(e for e in d["events"] if e["key"]==PASS)["coordinates"]=[15,0]
        with self.assertRaisesRegex(ValueError,"physical portal"):
            boundary(self.with_change(STARTERS,change))

    def test_reference_cannot_claim_geometry(self):
        def change(d):
            next(e for e in d["maps"] if e["id"]==4047)["source"]="authored_opening"
        with self.assertRaisesRegex(ValueError,"reference-only"):
            boundary(self.with_change(CANDIDATE,change))

    def test_unpinned_index_not_parsed(self):
        with self.assertRaisesRegex(ValueError,"bytes changed"):
            donor_names(b"invalid donor")
