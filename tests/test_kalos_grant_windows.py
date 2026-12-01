"""Windows-only fixture structure and exact authored trainer extraction."""
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
import zlib

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"qa/kalos_grant_windows"),str(ROOT/"qa/kalos_fossil_windows")]
import grant_case as g


class WindowsGrant(unittest.TestCase):
    def test_exact_source_roster_without_unrelated_pbs_records(self):
        with TemporaryDirectory() as local:
            p=Path(local)
            (p/"PBS").mkdir()
            (p/"PBS/trainer_types.txt").write_text("[STOCK]\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"não contém"):
                g.grant_fragments(p)
            species={s for s,_ in g.cyllage.ROSTER}
            species|={s for _,_,team in g.cyllage.TRAINERS for s,*_ in team}
            moves={m for _,move_list in g.cyllage.ROSTER for m in move_list}
            (p/"PBS/pokemon.txt").write_text("".join(f"[{s}]\n" for s in sorted(species)),encoding="utf-8")
            (p/"PBS/moves.txt").write_text("".join(f"[{m}]\n" for m in sorted(moves)),encoding="utf-8")
            data=g.grant_fragments(p)
            self.assertEqual(data["PBS/trainer_types_kalos_cyllage.txt"].splitlines()[0],b"[BLUE_KALOS_GRANT]")
            raw=data["PBS/trainers_kalos_cyllage.txt"]
            self.assertEqual([line for line in raw.splitlines() if line.startswith(b"[")],[b"[BLUE_KALOS_GRANT,Grant,0]"])
            self.assertIn(b"Pokemon = AMAURA,25",raw)
            self.assertIn(b"Pokemon = TYRUNT,25",raw)
            self.assertIn(b"Moves = AURORABEAM,ROCKTOMB,THUNDERWAVE,TAKEDOWN",raw)
            self.assertIn(b"Moves = ROCKTOMB,BITE,STOMP",raw)
            (p/"PBS/trainer_types.txt").write_text("[BLUE_KALOS_GRANT]\n",encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"já está instalada"):
                g.grant_fragments(p)

    def test_sparse_checkouts_have_our_own_source(self):
        for name in g.RUNTIME:
            self.assertIn(b"module BlueKalos",g.read(ROOT,f"scripts/regions/{name}"))
        self.assertIn(b"module BlueRegions",g.read(ROOT,g.REGIONS_RUBY))
        self.assertIn(b"DECADES_VERIFIED = false",g.region_data(ROOT))
        maps=g.w.opening_layouts(route_seven=True,connecting=True,ambrette=True,glittering=True,cyllage_mode=True)
        self.assertEqual(maps[g.CITY]["links"][g.GYM]["trigger"],[24,6])
        self.assertEqual(maps[g.GYM]["links"][g.CITY]["standing"],[12,21])
        ids=g.aliases({1:None},["Map001.rxdata","Map002.rxdata"],(3,4))
        self.assertFalse(set(ids.values())&{1,2,3,4})

    @unittest.skipUnless(os.getenv("KALOS_EXACT_WINDOWS_AUTHOR") and os.getenv("KALOS_EXACT_WINDOWS_STOCK"),
        "optional exact local stock and author")
    def test_actual_stock_and_original_gym_donor_geometry(self):
        base=Path(os.environ["KALOS_EXACT_WINDOWS_STOCK"])
        donor=Path(os.environ["KALOS_EXACT_WINDOWS_AUTHOR"])
        tiles=g.loads(g.read(base,"Data/Tilesets.rxdata"))
        sheets,art,merged=g.gym_palettes(donor,tiles)
        self.assertEqual(len(g.loads(merged)),len(tiles)+2)
        self.assertEqual(g.loads(merged)[:len(tiles)],tiles)
        self.assertEqual(set(sheets),{"5","36"})
        self.assertFalse(any("Interior general" in p for p in art))
        idx=g.loads(g.read(base,"Data/MapInfos.rxdata"))
        refs=g.compiled_map_refs(base)
        ids=g.aliases(idx,[p.name for p in (base/"Data").iterdir()],refs)
        self.assertFalse(set(ids.values())&refs)
        maps,route=g.geometry(donor,sheets,ids)
        self.assertEqual(len(maps),2)
        self.assertEqual(g.Counter(row[0] for row in route),{"W":50,"T":2,"N":1,"F":1,"R":1})
        self.assertEqual([row for row in route if row[0] not in "WT"],[(op,ids[g.GYM],11,3,905,6) for op in "NFR"])
        gym=g.loads(maps[f"Map{ids[g.GYM]:03}.rxdata"])
        e=gym.attrs["@events"][905].attrs
        self.assertEqual((e["@name"],e["@x"],e["@y"]),(b"KALOS_LEADER_GRANT",12,3))
        self.assertIn(b"BlueKalosCyllage.grant",e["@pages"][0].attrs["@list"][0].attrs["@parameters"])
        initial=g.loads(g.read(base,"Data/Scripts.rxdata"))
        revised=g.loads(g.patch_scripts(g.read(base,"Data/Scripts.rxdata")))
        changes=[(x,y) for x,y in zip(initial,revised,strict=True) if x!=y]
        self.assertEqual(len(changes),1)
        self.assertEqual(changes[0][0][1],b"Main")
        self.assertIn(b"grant-windows-qa.rb",zlib.decompress(changes[0][1][2]))
        items=os.getenv("KALOS_EXACT_WINDOWS_ITEM_DB")
        if items:
            raw=Path(items).read_bytes()
            self.assertEqual(g.w.git_blob(raw),g.w.GIT_BLOBS["Data/items.dat"])
            native=g.loads(raw)["TM39"].attrs
            self.assertEqual((native["@id"],native["@move"],native["@field_use"],native["@consumable"]),
                ("TM39","ROCKTOMB",5,True))
