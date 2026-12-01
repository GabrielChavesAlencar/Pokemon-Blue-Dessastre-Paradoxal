"""Structural QA; the native receipt only comes from the separate Game.exe step."""
import os
from pathlib import Path
import struct
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"qa/kalos_r17_native"),str(ROOT/"scripts/regions"),str(ROOT)]
import full_opening_overlay as fixture
from server.ruby_marshal import RubyData


def table(values):
    n=len(values)
    return RubyData("Table",struct.pack("<5i",1,n,1,1,n)+struct.pack(f"<{n}H",*values))


def shape_only(layout):
    out={}
    barriers={"5":{808,809},"7":{542}}
    for role in barriers:
        known={0,384}
        for item in layout.values():
            if item["kanto_map_role"]==role:
                for row in item["local_tile_slots"]:
                    for cell in row:
                        known.update([cell] if type(cell) is int else cell)
        n=max(known)+1
        out[role]=(int(role),table([15 if i in barriers[role] else 0 for i in range(n)]).data,
                   n,known,"synthetic-not-art",table([2 if i==384 else 0 for i in range(n)]))
    return out


class OpeningOverlay(unittest.TestCase):
    def test_aliases_do_not_expose_occupied_or_protected(self):
        existing={1,2,3,*range(24,276)}
        files={f"Map{i:03d}.rxdata" for i in existing}|{"map004.rxdata"}
        got=fixture.aliases(existing,files)
        self.assertEqual(len(set(got.values())),11)
        self.assertEqual(set(got),set(fixture.LABELS))
        self.assertFalse(set(got.values()) & (fixture.EXCLUDED|existing|{4}))
        self.assertRaisesRegex(ValueError,"Indexed map",fixture.aliases,existing,files-{"Map001.rxdata"})

    def verify_shape(self,sheets,steps):
        ids=fixture.aliases({1,2},{"Map001.rxdata","Map002.rxdata"})
        files,route,receipt=fixture.payload(fixture.opening_layouts(),sheets,ids,"Object sign")
        self.assertEqual(receipt["sequence"][0],"QUARTO")
        self.assertEqual(receipt["sequence"][-1],"SANTALUNE")
        self.assertEqual(receipt["counts"],{"W":steps,"T":18,"D":1,"A":3,"H":1,"C":1})
        self.assertEqual(len(route.splitlines()),steps+24)
        self.assertEqual(set(files),{f"Map{i:03d}.rxdata" for i in ids.values()})
        transferred, gates=set(),[]
        for name,num in ids.items():
            for event in fixture.loads(files[f"Map{num:03d}.rxdata"]).attrs["@events"].values():
                page,=event.attrs["@pages"]
                commands=[c.attrs for c in page.attrs["@list"]]
                for command in commands:
                    if command["@code"]==201:
                        mode,target,x,y,direction,fade=command["@parameters"]
                        self.assertEqual(mode,0)
                        self.assertIn(target,ids.values())
                        self.assertIn(direction,{2,4,6,8})
                        transferred.add((num,target))
                if commands[0]["@code"]==111:
                    gates.append((name,commands[0]["@parameters"][0]))
        self.assertEqual(len(transferred),20)
        self.assertTrue(all((b,a) in transferred for a,b in transferred))
        self.assertEqual(gates,[("AQUACORDE",12)])

    def test_structural_roundtrip(self):
        self.verify_shape(shape_only(fixture.opening_layouts()),278)

    @unittest.skipUnless(os.getenv("KALOS_AUTHOR_QA"),"physical donor not available")
    def test_canonical_donor_bytes(self):
        donor=Path(os.environ["KALOS_AUTHOR_QA"]).resolve(strict=True)
        native=fixture.loads(fixture.read(donor,"Data/Tilesets.rxdata"))
        sheets={r:fixture.native_role(donor,r,int(r),native)[0] for r in ("5","7")}
        self.verify_shape(sheets,282)
