from dataclasses import replace
import struct
import unittest
import zlib
import galar_b03_bede_mine_roster as p

def chunk(name,data):
    return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data))

class TestBedeFirstMine(unittest.TestCase):
    def test_synthesized_minimal_fixtures(self):
        types, team, credit=p.fixtures()
        self.assertIn("BaseMoney = 0\n",types)
        self.assertIn(f"[{p.TYPE},Bede]",team)
        self.assertLess(team.index("SOLOSIS,13"),team.index("GOTHITA,15"))
        self.assertLess(team.index("GOTHITA,15"),team.index("HATENNA,16"))
        self.assertIn("Moves = PSYBEAM,TICKLE,POUND",team)
        self.assertNotIn("Item",team)
        self.assertNotIn("LoseText",team)
        self.assertIn("Brumirage",credit)
    def test_other_phase_rejected(self):
        for team in (tuple(reversed(p.TEAM)),p.TEAM+(p.TEAM[0],),(replace(p.TEAM[0],level=21),*p.TEAM[1:])):
            with self.assertRaises(ValueError):
                p.fixtures(team)
    def test_refuse_missing_or_duplicate_catalog_keys(self):
        for data in (b"[OTHER]\n",b"[POUND]\n[POUND]\n",b"[POUND]\nName=A\nName=B\n"):
            with self.assertRaises(ValueError):
                p.sections(data,{"POUND"})
    def test_canonical_diff_blocks_same_move_id_with_different_semantics(self):
        keys=("Name","Type","Power","TotalPP","EffectChance","FunctionCode")
        rows={move:{k:str(v) for k,v in zip(keys,row) if v is not None} for move,row in p.CANON.items()}
        self.assertEqual(p.raw_differences(rows),[])
        rows["POUND"]["FunctionCode"]="HitTwoToFiveTimes"
        self.assertEqual(p.raw_differences(rows),["POUND"])
    def test_png_probe_is_transparent_and_strict(self):
        head=struct.pack(">IIBBBBB",32,32,8,6,0,0,0)
        png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",head)+chunk(b"IDAT",zlib.compress(b"\x00"*(32*129)))+chunk(b"IEND",b"")
        self.assertEqual(p.png_info(png)[:2],(32,32))
        for invalid in (b"<html>",png[:-1],png+b"\x00",png.replace(head,head[:-3]+b"\x01\x00\x00")):
            with self.assertRaises(ValueError):
                p.png_info(invalid)

if __name__ == "__main__":
    unittest.main()
