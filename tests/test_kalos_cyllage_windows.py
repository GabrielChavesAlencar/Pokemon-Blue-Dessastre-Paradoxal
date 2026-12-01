"""Detached Windows checks; authentic data test does not launch Game.exe."""
import os
from pathlib import Path
import sys
import unittest
import zlib

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"qa/kalos_cyllage_windows"),str(ROOT/"qa/kalos_fossil_windows")]
import compose as c


class CyllageStockProof(unittest.TestCase):
    def test_exact_safely_loaded_sparse_inputs(self):
        self.assertEqual(len(c.SCOPE),7)
        data=c.w.opening_layouts(route_seven=True,connecting=True,ambrette=True,glittering=True,cyllage_mode=True)
        self.assertTrue(set(c.SCOPE)<=set(data))
        for name in c.RUNTIME:
            self.assertIn(b"module BlueKalos",c.read(ROOT,f"scripts/regions/{name}"))
        self.assertIn(b"module BlueRegions",c.read(ROOT,c.REGIONS_RUBY))
        self.assertIn(b"DECADES_VERIFIED = false",c.region_data(ROOT))
        for a,b in c.EDGES:
            self.assertIn(b,data[a]["links"])
        self.assertNotIn("R10",data[c.CITY]["links"])
        self.assertEqual(data[c.COAST]["links"][c.CITY]["trigger"],[10,0])
        self.assertEqual(data[c.CITY]["links"][c.COAST]["standing"],[16,25])

    def test_quarantined_selection_never_reuses_reserved(self):
        old={1:None,2:None}
        names=("Map001.rxdata","Map002.rxdata","Map003.rxdata")
        own=c.aliases(old,names,(4,5,6))
        self.assertFalse(set(own.values())&{1,2,3,4,5,6})
        self.assertEqual(set(own),set(c.SCOPE))
        with self.assertRaisesRegex(ValueError,"stock map is missing"):
            c.aliases(old,names[1:],())

    @unittest.skipUnless(os.getenv("KALOS_EXACT_WINDOWS_AUTHOR") and os.getenv("KALOS_EXACT_WINDOWS_STOCK"),
        "optional exact lawful donor and stock inputs")
    def test_exact_original_windows_geometry_and_gate_commands(self):
        source=Path(os.environ["KALOS_EXACT_WINDOWS_AUTHOR"])
        stock=Path(os.environ["KALOS_EXACT_WINDOWS_STOCK"])
        indexed=c.loads(c.read(stock,"Data/MapInfos.rxdata"))
        keep=c.compiled_map_refs(stock)
        ids=c.aliases(indexed,[p.name for p in (stock/"Data").iterdir()],keep)
        sheets,_graphics,_palette=c.palettes(source,c.loads(c.read(stock,"Data/Tilesets.rxdata")))
        maps,route=c.geometry(source,sheets,ids)
        self.assertEqual(len(maps),7)
        self.assertFalse(set(ids.values())&keep)
        self.assertEqual(c.Counter(row[0] for row in route),
            {"W":275,"T":10,"D":1,"B":2,"P":1,"S":1,"G":1,"N":1,"H":1,"K":1})
        fixture=c.loads(maps[f"Map{ids[c.COAST]:03d}.rxdata"])
        gate=fixture.attrs["@events"][2]
        self.assertEqual((gate.attrs["@x"],gate.attrs["@y"]),(10,0))
        cmds=[o.attrs for o in gate.attrs["@pages"][0].attrs["@list"]]
        self.assertEqual([o["@code"] for o in cmds],[111,201,0,411,355,0,412,0])
        self.assertEqual(cmds[0]["@parameters"],[12,b"BlueKalosCyllage.coast_open?"])
        self.assertEqual(cmds[1]["@parameters"],[0,ids[c.CITY],16,25,8,0])
        self.assertEqual(cmds[4]["@parameters"],[b"BlueKalosCyllage.coast_blocked"])
        before=c.loads(c.read(stock,"Data/Scripts.rxdata"))
        after=c.loads(c.patch_scripts(c.read(stock,"Data/Scripts.rxdata")))
        edits=[(a,b) for a,b in zip(before,after,strict=True) if a!=b]
        self.assertEqual(len(edits),1)
        self.assertEqual(edits[0][0][1],b"Main")
        self.assertIn(b"cyllage-windows-qa.rb",zlib.decompress(edits[0][1][2]))
