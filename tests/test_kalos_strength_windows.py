"""Stock Windows Strength contract versus actual authored Route 10 fixture."""
from pathlib import Path
import os
import sys
import unittest
import zlib

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"qa/kalos_strength_windows"),str(ROOT/"qa/kalos_r10_windows"),
              str(ROOT/"qa/kalos_fossil_windows")]
import strength_case as c


class WindowsStrength(unittest.TestCase):
    def test_scope_and_existing_runtime_loaded(self):
        authored=c.w.opening_layouts(route_seven=True,connecting=True,ambrette=True,
                                     glittering=True,cyllage_mode=True,field_mode=True)
        self.assertEqual(set(authored[c.ROAD]["links"]),{c.CITY})
        self.assertEqual(authored[c.ROAD]["landmarks"]["boulder"],c.ORIGIN)
        self.assertEqual(authored[c.ROAD]["landmarks"]["reentrancia"],(28,11))
        for name in c.RUNTIME:
            self.assertIn(b"module BlueKalos",c.read(ROOT,f"scripts/regions/{name}"))
        self.assertIn(b"module BlueRegions",c.read(ROOT,c.REGIONS_RUBY))
        self.assertIn(b"DECADES_VERIFIED = false",c.region_data(ROOT))

    @unittest.skipUnless(os.getenv("KALOS_EXACT_WINDOWS_AUTHOR") and os.getenv("KALOS_EXACT_WINDOWS_STOCK"),
        "optional exact local stock and original FRLG assets")
    def test_identical_authored_bytes_and_actual_pre_post_annex_route(self):
        source=Path(os.environ["KALOS_EXACT_WINDOWS_AUTHOR"])
        base=Path(os.environ["KALOS_EXACT_WINDOWS_STOCK"])
        old=c.loads(c.read(base,"Data/Tilesets.rxdata"))
        sheets,_,_=c.outside_palette(source,old)
        index=c.loads(c.read(base,"Data/MapInfos.rxdata"))
        ids=c.aliases(index,[p.name for p in (base/"Data").iterdir()],c.compiled_map_refs(base))
        maps,steps=c.geometry(source,sheets,ids)
        self.assertEqual(maps,c.r.geometry(source,sheets,ids)[0])
        self.assertEqual(c.Counter(x[0] for x in steps),{"W":84,"T":2,"H":1,"B":1,"L":1,"N":1,"P":1,"G":1,"X":1})
        middle=[row for row in steps if row[0] not in "WTH"]
        self.assertEqual([row[0] for row in middle],list("BLNPGX"))
        self.assertTrue(all(row[1:]==(ids[c.ROAD],24,13,1001,8) for row in middle[:4]))
        self.assertTrue(all(row[1:]==(ids[c.ROAD],27,11,1002,6) for row in middle[4:]))
        push=next(i for i,row in enumerate(steps) if row[0]=="P")
        self.assertFalse(any(row[1:4]==(ids[c.ROAD],*c.ANNEX) for row in steps[:push]))
        self.assertTrue(any(row[1:4]==(ids[c.ROAD],*c.ANNEX) for row in steps[push+1:]))

    @unittest.skipUnless(os.getenv("KALOS_EXACT_WINDOWS_SPECIES_DB"),"optional original pinned species.dat")
    def test_machop_stock_learns_strength_but_all_four_slots_start_taken(self):
        path=Path(os.environ["KALOS_EXACT_WINDOWS_SPECIES_DB"])
        data=path.read_bytes()
        self.assertEqual(c.w.git_blob(data),c.w.GIT_BLOBS["Data/species.dat"])
        fields=c.loads(data)["MACHOP"].attrs
        self.assertIn("STRENGTH",fields["@egg_moves"])
        self.assertNotIn("STRENGTH",fields["@tutor_moves"])
        entries=[move for level,move in fields["@moves"] if 0<=level<=1]
        unique=list(dict.fromkeys(reversed(entries)))[::-1]
        self.assertEqual(len(unique),8)
        self.assertEqual(unique[-4:],["DYNAMICPUNCH","BULLETPUNCH","STONEEDGE","BULKUP"])
        self.assertNotIn("STRENGTH",unique[-4:])

    @unittest.skipUnless(os.getenv("KALOS_EXACT_WINDOWS_STOCK"),"optional exact original Scripts.rxdata")
    def test_real_stock_badge_count_and_hidden_move_code(self):
        base=Path(os.environ["KALOS_EXACT_WINDOWS_STOCK"])
        scripts=c.loads(c.read(base,"Data/Scripts.rxdata"))
        by_name={name:zlib.decompress(raw) for _,name,raw in scripts}
        self.assertRegex(by_name[b"Settings"],rb"FIELD_MOVES_COUNT_BADGES = true")
        self.assertRegex(by_name[b"Settings"],rb"BADGE_FOR_STRENGTH\s*= 0")
        self.assertIn(b"$player.badge_count >= badge",by_name[b"Overworld_FieldMoves"])
        self.assertIn(b"def pbUseItemOnPokemon(item, pkmn, scene)",by_name[b"Item_Utilities"])
        self.assertIn(b"pbLearnMove(pkmn, machine, false, true)",by_name[b"Item_Utilities"])
        self.assertIn(b"$PokemonMap&.addMovedEvent(@event_id)",by_name[b"Interpreter"])
        raw=os.getenv("KALOS_EXACT_WINDOWS_ITEM_DB")
        if raw:
            data=Path(raw).read_bytes()
            self.assertEqual(c.w.git_blob(data),c.w.GIT_BLOBS["Data/items.dat"])
            slots=c.loads(data)
            self.assertEqual({k:(slots[k].attrs["@move"],slots[k].attrs["@field_use"],slots[k].attrs["@consumable"])
                              for k in ("HM04","TM73")},{"HM04":("STRENGTH",4,False),"TM73":("THUNDERWAVE",5,True)})
