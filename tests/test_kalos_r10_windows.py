"""Independent Windows Route 10 stage; no false Game.exe result."""
from pathlib import Path
import os
import sys
import unittest
import zlib

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"qa/kalos_r10_windows"),str(ROOT/"qa/kalos_fossil_windows")]
import route_case as c


class NorthGate(unittest.TestCase):
    def test_sparse_contains_exact_source(self):
        for name in c.RUNTIME:
            self.assertIn(b"module BlueKalos",c.read(ROOT,f"scripts/regions/{name}"))
        self.assertIn(b"module BlueRegions",c.read(ROOT,c.REGIONS_RUBY))
        self.assertIn(b"DECADES_VERIFIED = false",c.region_data(ROOT))
        layouts=c.w.opening_layouts(route_seven=True,connecting=True,ambrette=True,glittering=True,
                                    cyllage_mode=True,field_mode=True)
        self.assertEqual(layouts[c.CITY]["links"][c.ROAD]["trigger"],[17,0])
        self.assertEqual(layouts[c.ROAD]["links"][c.CITY]["standing"],[16,25])
        self.assertEqual(set(layouts[c.ROAD]["links"]),{c.CITY})
        self.assertNotIn("CAVERNA_NORTE",layouts[c.CITY]["links"])

    def test_no_alias_overlaps_with_bundle_or_stock_refs(self):
        ids=c.aliases({1:None},("Map001.rxdata","Map002.rxdata"),(3,4))
        self.assertFalse(set(ids.values())&{1,2,3,4})
        self.assertEqual(set(ids),set(c.SCOPE))
        with self.assertRaisesRegex(ValueError,"A stock map is missing"):
            c.aliases({1:None},(),())

    @unittest.skipUnless(os.getenv("KALOS_EXACT_WINDOWS_AUTHOR") and os.getenv("KALOS_EXACT_WINDOWS_STOCK"),
        "optional exact local stock and original author assets")
    def test_real_role5_gate_and_local_events(self):
        source=Path(os.environ["KALOS_EXACT_WINDOWS_AUTHOR"])
        base=Path(os.environ["KALOS_EXACT_WINDOWS_STOCK"])
        old=c.loads(c.read(base,"Data/Tilesets.rxdata"))
        sheet,art,merged=c.outside_palette(source,old)
        self.assertEqual(c.loads(merged)[:-1],old)
        self.assertEqual(set(sheet),{"5"})
        self.assertEqual(len(art),8)
        index=c.loads(c.read(base,"Data/MapInfos.rxdata"))
        ids=c.aliases(index,[p.name for p in (base/"Data").iterdir()],c.compiled_map_refs(base))
        maps,steps=c.geometry(source,sheet,ids)
        self.assertEqual(len(maps),2)
        self.assertEqual(c.Counter(r[0] for r in steps),{"W":120,"B":2,"T":2,"H":1,"D":1,"S":1,"P":1,"R":1})
        city=c.loads(maps[f"Map{ids[c.CITY]:03d}.rxdata"]).attrs["@events"]
        gate=[x.attrs for x in city[5].attrs["@pages"][0].attrs["@list"]]
        self.assertEqual([x["@code"] for x in gate],[111,201,0,411,355,0,412,0])
        self.assertEqual(gate[0]["@parameters"],[12,b"BlueKalosCyllageField.route_open?"])
        self.assertEqual(gate[1]["@parameters"],[0,ids[c.ROAD],16,25,8,0])
        self.assertEqual(gate[4]["@parameters"],[b"BlueKalosCyllageField.route_blocked"])
        road=c.loads(maps[f"Map{ids[c.ROAD]:03d}.rxdata"]).attrs["@events"]
        rock=road[1001].attrs
        self.assertEqual((rock["@name"],rock["@x"],rock["@y"]),(b"KALOS_R10_STRENGTH_BOULDER",24,12))
        self.assertTrue(any(b"prepare_push" in param for p in rock["@pages"][0].attrs["@list"]
                            for param in p.attrs["@parameters"] if isinstance(param,bytes)))
        name=rock["@pages"][0].attrs["@graphic"].attrs["@character_name"]
        self.assertEqual(name,b"Object boulder")
        before=c.loads(c.read(base,"Data/Scripts.rxdata"))
        after=c.loads(c.patch_scripts(c.read(base,"Data/Scripts.rxdata")))
        changes=[(a,b) for a,b in zip(before,after,strict=True) if a!=b]
        self.assertEqual(len(changes),1)
        self.assertEqual(changes[0][0][1],b"Main")
        self.assertIn(b"r10-windows-qa.rb",zlib.decompress(changes[0][1][2]))
        itemdb=os.getenv("KALOS_EXACT_WINDOWS_ITEM_DB")
        if itemdb:
            raw=Path(itemdb).read_bytes()
            self.assertEqual(c.w.git_blob(raw),c.w.GIT_BLOBS["Data/items.dat"])
            v=c.loads(raw)["HM04"].attrs
            self.assertEqual((v["@id"],v["@move"],v["@field_use"],v["@consumable"]),("HM04","STRENGTH",4,False))
