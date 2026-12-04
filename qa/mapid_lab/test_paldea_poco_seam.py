"""Source-only validation of A02b's scratch transfer command and returned topology."""
from copy import deepcopy
import os
from pathlib import Path
import unittest

import paldea_poco_seam as seam
import paldea_cabo_poco as cabo
import paldea_poco_path as poco


class Seam(unittest.TestCase):
    def setUp(self):
        self.spec,self.reg,self.candidate,self.ca,self.po=seam.local_inputs()

    def test_true_reverse_and_kept_caps(self):
        edges=seam.validate(self.spec)
        self.assertEqual({e["source"] for e in edges},{8000,8028})
        self.assertEqual(edges[1]["arrival"],edges[0]["approach"])
        self.assertEqual(edges[0]["arrival"],edges[1]["approach"])
        self.assertNotEqual(edges[0]["arrival"],edges[1]["threshold"])
        self.assertNotEqual(edges[1]["arrival"],edges[0]["threshold"])
        self.assertEqual(len(self.spec["retained_caps"]),3)

    def test_a_foreign_or_non_reciprocal_destination_is_rejected(self):
        bad=deepcopy(self.spec)
        bad["edges"][1]["destination"]=8029
        with self.assertRaisesRegex(ValueError,"unowned endpoint"):
            seam.validate(bad)
        bad=deepcopy(self.spec)
        bad["edges"][1]["arrival"]=bad["edges"][0]["threshold"]
        with self.assertRaisesRegex(ValueError,"instant retrigger"):
            seam.validate(bad)

    def test_structural_pair_changes_only_one_tile_per_from_map(self):
        fixtures={8000:(self.ca,cabo.layout),8028:(self.po,poco.terrain)}
        blockers={96,1668,1185}
        model=[15 if i in blockers else 0 for i in range(4400)]
        for e in seam.validate(self.spec):
            spec,build=fixtures[e["source"]]
            prior=cabo.pack(spec,1,build(spec))
            out=seam.overlay_one(prior,e,model)
            self.assertEqual(out,seam.overlay_one(prior,e,model))
            self.assertFalse(cabo.loads(prior).attrs["@events"])
            event=cabo.loads(out).attrs["@events"][1].attrs
            self.assertEqual([event["@x"],event["@y"]],e["threshold"])
            page=event["@pages"][0].attrs
            self.assertEqual(page["@trigger"],1)
            self.assertEqual(page["@list"][0].attrs["@parameters"],[0,e["destination"],*e["arrival"],e["direction"],0])

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"official FRLG extraction not provided")
    def test_exact_kanto_role_and_byte_preserved_index(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve()
        files,proof=seam.prepare(lambda rel:cabo.read(root,rel),"source",self.spec,self.reg,self.candidate,self.ca,self.po)
        self.assertEqual(set(files),{"Data/Map8000.rxdata","Data/Map8028.rxdata","Data/MapInfos.rxdata"})
        self.assertEqual(proof["old_index_entries_preserved"],221)
        self.assertFalse(proof["native_roundtrip_tested"])
        self.assertFalse(proof["live_transfers_activated"])


if __name__=="__main__":
    unittest.main()
