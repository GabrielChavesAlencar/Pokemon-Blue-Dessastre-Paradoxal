"""A03j uses the pinned Museum palette receipt; optional original FRLG source audit."""
from copy import deepcopy
import os
from pathlib import Path
import unittest

import paldea_a03j_player_home as home


class HouseTest(unittest.TestCase):
    def setUp(self):
        cabo=home.cabo
        self.registry=cabo.json_read(cabo.HERE/"extended_registry.json")
        self.catalog=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
        self.exterior=cabo.json_read(cabo.HERE/"paldea_cabo_poco_layout.json")
        receipt=cabo.json_read(cabo.HERE/"paldea_academy_foyer_palette_receipt.json")
        self.passage,self.priority=[15]*568,[0]*568
        for k,v in receipt["passage"].items():
            self.passage[int(k)]=v
        for k,v in receipt["priority"].items():
            self.priority[int(k)]=v
        self.assertEqual(receipt["table_sha256"],home.foyer.TABLES)
        self.assertEqual(receipt["proof"]["palette_art_sha256"],home.foyer.ART_SHA)

    def test_serialized_numbered_candidate_still_has_two_sealed_floors(self):
        old=deepcopy((self.registry,self.catalog,self.exterior))
        raw,proof=home.compose(*old,self.passage,self.priority)
        self.assertEqual((proof["map_id"],proof["upstairs_cells"],proof["downstairs_cells"],
                          proof["sealed_caps"],proof["landmarks"]),(8027,338,339,3,8))
        self.assertEqual((proof["owner_activated"],proof["safe_fallback_certified"],proof["mapinfos_written"],
                          proof["transfers"],proof["live_events"],proof["installed"]),
                         (False,False,False,0,0,False))
        self.assertEqual(old,(self.registry,self.catalog,self.exterior))
        self.assertEqual(raw,home.compose(*old,self.passage,self.priority)[0])
        print(home.MARKER,proof)

    def test_both_stairs_and_front_door_refuse_any_opening(self):
        for name,(x,y) in home.CAPS.items():
            with self.subTest(name=name):
                layers=home.geometry()
                layers[1][x+y*home.W]=0
                with self.assertRaisesRegex(ValueError,"must remain sealed"):
                    home.verify(layers,self.passage,self.priority)

    def test_rejects_shared_floor_or_invented_owner_link(self):
        layers=home.geometry()
        for x in (17,18):
            layers[1][x+9*home.W]=0
        with self.assertRaisesRegex(ValueError,"must remain sealed"):
            home.verify(layers,self.passage,self.priority)
        wrong=deepcopy(self.catalog)
        next(row for row in wrong["maps"] if row["id"]==8027)["key"]="paldea:sv:nemona_home"
        with self.assertRaisesRegex(ValueError,"unreviewed player-home reservation"):
            home.compose(self.registry,wrong,self.exterior,self.passage,self.priority)

    def test_rejects_pointing_to_nemonas_exterior(self):
        wrong=deepcopy(self.exterior)
        wrong["landmarks"]["player_home_front"]=wrong["landmarks"]["nemona_home_front"]
        with self.assertRaisesRegex(ValueError,"facade"):
            home.ownership(self.registry,self.catalog,wrong)

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"), "light CI uses pinned palette receipt")
    def test_optional_exact_frlg_source_bytes(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve(strict=True)
        old,ps,prio=home.foyer.anchor(lambda rel:home.cabo.read(root,rel))
        self.assertNotIn(home.MAP_ID,old)
        self.assertEqual(home.compose(self.registry,self.catalog,self.exterior,ps,prio),
               home.compose(self.registry,self.catalog,self.exterior,self.passage,self.priority))


if __name__=="__main__":
    unittest.main()
