"""A04ab near-term native fixture invariants, no Game.exe or archived files."""
from copy import deepcopy
from hashlib import sha256
import unittest

import paldea_a04ab_academy_stage as a


class ClosedAcademyPair(unittest.TestCase):
    def setUp(self):
        get=lambda p:a.cabo.json_read(a.cabo.HERE/p)
        self.layout=get(a.walk.city.LAYOUT)
        city=get("paldea_a04aa_academy_approach_receipt.json")["city_passage"]
        hall=get("paldea_academy_foyer_palette_receipt.json")["passage"]
        self.maps={
            8002:a.cabo.loads(a.cabo.pack(self.layout,1,a.walk.city.terrain(self.layout))),
            8031:a.cabo.loads(a.cabo.pack({"width":a.foyer.W,"height":a.foyer.H},18,a.foyer.geometry())),
        }
        self.maps[8002].attrs["@events"]={301:a.fixture_event(8002)}
        self.passage={}
        for mid,n,rows in ((8002,4400,city),(8031,568,hall)):
            table=[15]*n
            for i,mask in rows.items():
                table[int(i)]=mask
            self.passage[mid]=table

    def test_exact_owners_and_reciprocal_away_facing_pose(self):
        a.ownership()
        self.assertEqual(a.transfer(8002),[0,8031,15,22,8,0])
        self.assertEqual(a.transfer(8031),[0,8002,26,9,2,0])

    def test_museum_label_and_bytes_must_match_the_installed_builder(self):
        data=a.cabo.pack({"width":a.foyer.W,"height":a.foyer.H},18,a.foyer.geometry())
        expected=sha256(data).hexdigest()
        get=lambda path:{"Data/Map300.rxdata":data}[path]
        info=a.cabo.RubyObject("RPG::MapInfo",{"@name":b"Museu de Pewter"})
        index={300:info}
        self.assertEqual(a.museum_map(get,index,expected)["@tileset_id"],18)
        with self.assertRaisesRegex(ValueError,"verified Kanto source-29 build receipt"):
            a.museum_map(get,index,"0"*64)
        for alias in (b"Pewter Museum", b"[Kanto preview] Museu de Pewter",
                      b"Museu de Pewter Annex"):
            with self.subTest(alias=alias):
                info.attrs["@name"]=alias
                with self.assertRaisesRegex(ValueError,"canonical Museu de Pewter name"):
                    a.museum_map(get,index,expected)

    def test_staging_never_changes_the_caps_or_existing_events(self):
        for mid in a.ROWS:
            with self.subTest(mid=mid):
                base=self.maps[mid]
                before=deepcopy(base.attrs)
                uploaded=a.overlay(a.cabo.serialize(base,a.EVENT_CLASSES),mid,self.passage[mid])
                staged=a.cabo.loads(uploaded).attrs
                self.assertEqual(staged["@data"],before["@data"])
                self.assertEqual({k:v for k,v in staged["@events"].items() if k!=a.ID},before["@events"])
                ev=staged["@events"][a.ID].attrs
                cold,hot=[y.attrs for y in ev["@pages"]]
                self.assertEqual(cold["@trigger"],0)
                self.assertEqual([c.attrs["@code"] for c in cold["@list"]],[0])
                self.assertEqual(hot["@trigger"],1)
                self.assertEqual(hot["@condition"].attrs["@self_switch_ch"],b"D")
                cmds=[x.attrs for x in hot["@list"]]
                self.assertEqual([c["@code"] for c in cmds],[111,201,412,0])
                self.assertEqual(cmds[0]["@parameters"],[12,a.COND])
                self.assertEqual(cmds[1]["@parameters"],a.transfer(mid))

    def test_reject_replacing_an_existing_foyer_event(self):
        m=self.maps[8031]
        m.attrs["@events"][a.ID]=a.fixture_event(8031)
        with self.assertRaisesRegex(ValueError,"sealed barrier"):
            a.overlay(a.cabo.serialize(m,a.EVENT_CLASSES),8031,self.passage[8031])

    def test_no_bogus_witness_or_school_scene(self):
        nonce="012345678901234567890123"
        for label,want in a.south.ATTEMPTS.items():
            row=[nonce,a.MARKER,label,str(want),"92","2","3","8002,26,42","resealed",
                 "same_party_wallet_bag_respawn","no_save","no_school_scene"]
            expected={"case":label,"decision":want}
            self.assertEqual(a.verify_witness("\n".join(row),nonce,expected)["native_steps"],92)
            for i in (0,4,5,6,7,8,9,10,11):
                wrong=row[:]
                wrong[i]="bad"
                with self.assertRaisesRegex(ValueError,"invalid Academy real walk"):
                    a.verify_witness("\n".join(wrong),nonce,expected)


if __name__=="__main__":
    unittest.main()
