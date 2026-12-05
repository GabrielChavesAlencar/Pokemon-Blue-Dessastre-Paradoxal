"""Light group uses the original pinned 7 KB graphic only for visual provenance."""
from hashlib import sha256
import unittest
from unittest.mock import patch
from urllib.request import urlopen

import paldea_a03q_clavell_living_stage as q


class ClavellLivingSource(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _,png,_,size=q.placeholder.CANDIDATES["clavell"]
        with urlopen(f"{q.placeholder.RAW}/{png}",timeout=20) as stream:
            cls.exact_clavell=stream.read(size+1)

    def setUp(self):
        c=q.cabo
        self.fixture=[c.json_read(c.HERE/name) for name in ("paldea_academy_foyer_palette_receipt.json",
                       "paldea_lighthouse_road_receipt.json","paldea_cabo_poco_layout.json")]
        outside=self.fixture[-1]
        inner=q.house.home
        self.original={
            q.house.INDEX:b"not modified index",
            q.house.ROUTE:b"not modified A03l route",
            "Data/Map8000.rxdata":q.house.overlay(c.pack(outside,1,c.layout(outside)),8000),
            q.ROOM:q.house.overlay(c.pack({"width":inner.W,"height":inner.H},
                                         inner.foyer.SLOT,inner.geometry()),8027)}
        # The exact FRLG archive is not copied into CI; reuse the A03p cold
        # serializer with a mock Mom byte pin only. The Clavell sprite is real.
        self.mom=b"synthetic Mom byte pin used only by this checked serializer test"

    def read(self,path):
        if path==q.CLAVELL_PNG:
            return self.exact_clavell
        self.assertEqual(path,q.predecessor.MOM_GRAPHIC)
        return self.mom

    def test_only_clavell_added_and_no_runtime_commands(self):
        with patch.object(q.intro,"MOM_ART_SHA",sha256(self.mom).hexdigest()):
            base=q.predecessor.with_mom(self.read,self.original)
            staged,report=q.prepare(self.read,self.original,*self.fixture)
        self.assertEqual([k for k in base if base[k]!=staged[k]],[q.ROOM])
        before,after=[q.cabo.loads(x[q.ROOM]).attrs for x in (base,staged)]
        self.assertEqual(set(after["@events"]),{401,402,403,451,452})
        self.assertTrue(all(after["@events"][i]==v for i,v in before["@events"].items()))
        clavell=after["@events"][452].attrs
        self.assertEqual((clavell["@x"],clavell["@y"]),(22,16))
        cold,hot=[p.attrs for p in clavell["@pages"]]
        self.assertEqual((cold["@trigger"],hot["@trigger"]),(0,0))
        self.assertEqual(cold["@graphic"].attrs["@character_name"],b"")
        self.assertEqual(hot["@graphic"].attrs["@character_name"],b"NPC_FRLG_Gentleman")
        self.assertEqual(hot["@condition"].attrs["@self_switch_ch"],b"C")
        self.assertEqual([t.attrs["@code"] for t in hot["@list"]],[355,0])
        self.assertEqual(hot["@list"][0].attrs["@parameters"],[b"PaldeaA03nPhysicalIntro.contact(452)"])
        self.assertEqual((report["ordinary_steps_from_mom"],report["frames"]),(14,16))
        self.assertEqual(report["steps"][-1],[4,22,17,True])
        self.assertFalse(any(report[k] for k in ("native_verified","owner_or_checkpoint_changed","installed",
                                               "starter_granted","new_ids","save_writes","new_pages_live_at_rest")))
        print(q.MARKER, "14 dry steps; exact 16-frame Kanto stand-in; 2 cold Actions; no save")

    def test_no_route_through_actor_or_furniture_and_no_sourced_art_substitution(self):
        for bad in (((22,9),(22,17)),((22,9),(23,9),(23,16),(22,17))):
            with self.assertRaisesRegex(ValueError,"exact dry detour"):
                q.route_proof(*self.fixture,bad)
        with self.assertRaisesRegex(ValueError,"pinned Git blob"):
            q.prepare(lambda path:b"unverified external sprite",self.original,*self.fixture)

    def test_isolated_existing_mom_page_cannot_be_replaced(self):
        with patch.object(q.intro,"MOM_ART_SHA",sha256(self.mom).hexdigest()):
            base=q.predecessor.with_mom(self.read,self.original)
            with self.assertRaisesRegex(ValueError,"occupied A03l actor space"):
                q.prepare(self.read,base,*self.fixture)


if __name__=="__main__":
    unittest.main()
