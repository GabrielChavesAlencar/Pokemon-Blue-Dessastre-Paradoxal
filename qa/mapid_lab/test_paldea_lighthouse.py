"""Sealed Farol tests; defaults deliberately do not claim source bytes or native play."""
from copy import deepcopy
import json
from hashlib import sha256
import os
from pathlib import Path
import unittest
import unittest.mock

import paldea_lighthouse as port


class Faro(unittest.TestCase):
    def setUp(self):
        self.doc,self.reg,self.cat=port.local_inputs()

    def fake_mask(self):
        p=[0]*4400
        for tile in {port.SEA,port.STONE,port.CAP}|{tile for r in port.FACADE for tile in r}:
            p[tile]=15
        return p

    def test_reserved_local_scope_and_component_separation(self):
        port.own(self.reg,self.cat)
        evidence=port.audit(self.doc,port.paint(self.doc),self.fake_mask())
        self.assertEqual(evidence["closed_caps"],5)
        self.assertEqual(evidence["lookout_cells"],48)
        self.assertGreater(evidence["lower_cells"],275)

    def test_direct_grotto_or_lab_connection_not_authored(self):
        d=deepcopy(self.doc)
        d["edges"][0]["candidate_target"]="paldea:sv:inlet_grotto"
        with self.assertRaisesRegex(ValueError,"unsigned lighthouse topology"):
            port.paint(d)
        bad=deepcopy(self.reg)
        bad["maps"][port.KEY]["state"]="implemented"
        with self.assertRaises(ValueError):
            port.own(bad,self.cat)

    def test_missing_caps_fail_and_rooftop_shortcut_denied(self):
        for _,_,(x,y),_,_ in port.EDGES:
            with self.subTest(x=x,y=y):
                layers=port.paint(self.doc)
                layers[1][x+y*port.W]=0
                with self.assertRaises(ValueError):
                    port.audit(self.doc,layers,self.fake_mask())
        layers=port.paint(self.doc)
        for y in range(7,12):
            layers[1][13+y*port.W]=0
        with self.assertRaisesRegex(ValueError,"future ladder"):
            port.audit(self.doc,layers,self.fake_mask())

    def test_passable_foreground_cannot_mask_wall(self):
        layers=port.paint(self.doc)
        layers[2][19+20*port.W]=2026
        with self.assertRaisesRegex(ValueError,"foreground bypass"):
            port.audit(self.doc,layers,self.fake_mask())

    def test_pack_preserves_neighbor_index_and_writes_no_event_or_palette(self):
        E=port.cabo.RubyObject
        candidate=(8000,8001,8002,8012,8028,8029)
        original={n:E("RPG::MapInfo",{"@name":f"Paldea{n}".encode(),
            "@parent_id":0,"@expanded":False,"@scroll_x":0,"@scroll_y":0,
            "@order":i+1}) for i,n in enumerate(candidate)}
        with unittest.mock.patch.object(port.cabo,"anchor_pallet",return_value=(original,7,self.fake_mask(),"synthetic")):
            package,proof=port.prepare(lambda x: b"", "source",self.doc,self.reg,self.cat)
        self.assertEqual(set(package),{port.INDEX,port.WORLD})
        index=port.cabo.loads(package[port.INDEX])
        self.assertEqual({k:v for k,v in index.items() if k!=8030},original)
        self.assertEqual(port.cabo.loads(package[port.WORLD]).attrs["@events"],{})
        self.assertEqual(proof["warps"],0)
        self.assertFalse(proof["runtime_tested"])
        print("MAPID_PALDEA_A03E_STATIC_SEALED_FIXTURE_ONLY",json.dumps(proof,ensure_ascii=False,sort_keys=True))

    def test_exact_readonly_passage_receipt_in_ci_without_archive_or_art(self):
        rec=port.cabo.json_read(port.cabo.HERE/"paldea_lighthouse_palette_receipt.json")
        self.assertEqual(rec["schema"],"blue-mapid-paldea-a03e-real-palette-receipt-v1")
        self.assertEqual(rec["archive_sha256"],"48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683")
        self.assertEqual(rec["pass_table_sha256"],port.cabo.TABLE_HASHES["@passages"])
        self.assertEqual(rec["controls_sha256"]["Graphics/Tilesets/Outside.png"],port.cabo.SHEET)
        self.assertEqual(rec["controls_sha256"]["Graphics/Autotiles/Sea without shore.png"],port.cabo.SEA_ART)
        self.assertEqual(rec["map_sha256"],"d4015b4d166dd985311cdd4f81e710864b1a166de5b326d380bc2ff13103df63")
        self.assertFalse(rec["native_tested"])
        self.assertEqual((rec["files_written"],rec["warps"],rec["prior_index_count"]),(0,0,221))
        plains=port.paint(self.doc)
        used={v for row in plains for v in row if v}
        flags={int(k):v for k,v in rec["used_passage_nibbles"].items()}
        self.assertEqual(used,flags.keys())
        self.assertEqual(len(flags),38)
        self.assertTrue(all(type(v) is int and 0<=v<16 for v in flags.values()))
        masks=[0]*4400
        for tile,flag in flags.items():
            masks[tile]=flag
        self.assertEqual(port.audit(self.doc,plains,masks),rec["stats"])
        packed=port.cabo.pack(self.doc,rec["palette_slot"],plains)
        self.assertEqual(sha256(packed).hexdigest(),rec["map_sha256"])
        print("MAPID_PALDEA_A03E_PINNED_KANTO_PASSAGES_CI_OK",json.dumps(rec["stats"],sort_keys=True))

    @unittest.skipUnless(os.getenv("BLUE_PALDEA_FRLG_ROOT"),"verified Kanto archive was not provided")
    def test_exact_kanto_palette_receipt_not_native(self):
        root=Path(os.environ["BLUE_PALDEA_FRLG_ROOT"]).resolve(strict=True)
        self.assertFalse((root/port.WORLD).exists())
        package,proof=port.prepare(lambda rel:port.cabo.read(root,rel),"source",self.doc,self.reg,self.cat)
        self.assertEqual(set(package),{port.WORLD,port.INDEX})
        self.assertEqual(proof["closed_caps"],5)
        exact=port.cabo.json_read(port.cabo.HERE/"paldea_lighthouse_palette_receipt.json")
        self.assertEqual(proof["map_sha256"],exact["map_sha256"])
        self.assertFalse(proof["installed"])
        print("MAPID_PALDEA_A03E_VERIFIED_KANTO_PASSAGES_IN_MEMORY",json.dumps(proof,ensure_ascii=False,sort_keys=True))


if __name__=="__main__":
    unittest.main()
