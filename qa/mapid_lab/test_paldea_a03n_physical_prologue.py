from copy import deepcopy
import unittest

import paldea_a03n_physical_prologue as p


class PrologueSource(unittest.TestCase):
    def setUp(self):
        r=lambda n:p.cabo.json_read(p.cabo.HERE/n)
        self.reg,self.catalog,self.outer=r("extended_registry.json"),r("paldea_lab_candidate.json"),r("paldea_cabo_poco_layout.json")
        self.inside,self.outside=r("paldea_academy_foyer_palette_receipt.json"),r("paldea_lighthouse_road_receipt.json")

    def test_separate_rooms_outside_and_only_cold_actions(self):
        before=deepcopy((self.reg,self.catalog,self.outer))
        maps,proof=p.compose(self.reg,self.catalog,self.outer,self.inside,self.outside)
        self.assertEqual(set(maps),{8027,8000})
        self.assertEqual((proof["action_contacts"],proof["home_actions"],proof["external_actions"]),(6,3,3))
        self.assertEqual((proof["starter_grants"],proof["region_owner_writes"],proof["saves_written"],proof["installed"]),
                         (0,0,0,False))
        expected={8027:{401,402,403,451,452,453},8000:{404,454,455,456}}
        for mid,raw in maps.items():
            events=p.cabo.loads(raw).attrs["@events"]
            self.assertEqual(set(events),expected[mid])
            for i in [key for key in events if key>=451]:
                cold,hot=[pg.attrs for pg in events[i].attrs["@pages"]]
                self.assertTrue(cold["@through"])
                self.assertEqual([op.attrs["@code"] for op in cold["@list"]],[0])
                self.assertFalse(cold["@condition"].attrs["@self_switch_valid"])
                self.assertEqual(hot["@trigger"],0)
                self.assertEqual(hot["@condition"].attrs["@self_switch_ch"],b"C")
                self.assertEqual([op.attrs["@code"] for op in hot["@list"]],[355,0])
                self.assertEqual(hot["@list"][0].attrs["@parameters"],[f"PaldeaA03nPhysicalIntro.contact({i})".encode()])
        self.assertEqual(before,(self.reg,self.catalog,self.outer))
        print(p.MARKER,proof)

    def test_external_choice_cannot_be_moved_to_player_home_desk(self):
        wrong=deepcopy(self.outer)
        wrong["landmarks"]["nemona_home_front"]=[24,18]
        with self.assertRaisesRegex(ValueError,"starter site must be exterior"):
            p.compose(self.reg,self.catalog,wrong,self.inside,self.outside)

    def test_no_arbitrary_replacement_sprite_provenance(self):
        with self.assertRaisesRegex(ValueError,"placeholder source or art changed"):
            p.authenticate_mother(b"false map",b"false graphic")
        self.assertEqual((p.MOM,p.CLAVELL),(b"FRLG_Pilot_NPC 28",b"NPC_FRLG_Gentleman"))


if __name__=="__main__":
    unittest.main()
