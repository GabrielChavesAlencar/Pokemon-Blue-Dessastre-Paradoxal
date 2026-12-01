"""Route 4 fixture structure, not a Game.exe gameplay receipt."""
import importlib.util
import os
from pathlib import Path
import struct
import unittest

ROOT=Path(__file__).resolve().parents[1]
loader=importlib.util.spec_from_file_location("r04",ROOT/"qa/kalos_r04_native/overlay.py")
q=importlib.util.module_from_spec(loader)
loader.loader.exec_module(q)
from server.ruby_marshal import RubyData


def table(rows):
    n=len(rows)
    return RubyData("Table",struct.pack("<5i",1,n,1,1,n)+struct.pack(f"<{n}H",*rows))


def structural_sheets():
    real=q.opening_layouts(post_viola=True)
    out={}
    masks={"5":{808,809},"7":{542}}
    for role in masks:
        known={0,384}
        for layout in real.values():
            if layout["kanto_map_role"]!=role:
                continue
            for line in layout["local_tile_slots"]:
                for cell in line:
                    known.update([cell] if type(cell) is int else cell)
        ceil=max(known)+1
        out[role]=(int(role),table([15 if i in masks[role] else 0 for i in range(ceil)]).data,
                   ceil,known,"synthetic-not-asset",table([2 if i==384 else 0 for i in range(ceil)]))
    return out


class R04Structure(unittest.TestCase):
    def test_occupancy_rejects_missing_indexed_files(self):
        with self.assertRaisesRegex(ValueError,"Original indexed"):
            q.temporary_ids({1,2},["Map001.rxdata"])
        found=q.temporary_ids(set(range(1,270)),[f"Map{i:03d}.rxdata" for i in range(1,272)])
        self.assertEqual(set(found),set(q.LABELS))
        self.assertFalse(set(found.values()) & (set(range(1,272))|q.EXCLUDED))
        self.assertEqual(len(set(found.values())),14)

    def verify(self,sheets,walks=None):
        ids=q.temporary_ids({1,2},["Map001.rxdata","Map002.rxdata"])
        blobs,rows,start=q.make(sheets,ids,"Object ball")
        self.assertEqual((len(blobs),start),(14,(ids["SANTALUNE"],15,11)))
        if walks is not None:
            self.assertEqual(sum(row[0]=="W" for row in rows),walks)
        all_edges=set()
        checks={}
        for name,mid in ids.items():
            row=q.loads(blobs[f"Map{mid:03d}.rxdata"]).attrs
            for eid,event in row["@events"].items():
                page,=event.attrs["@pages"]
                ops=[cmd.attrs for cmd in page.attrs["@list"]]
                for op in ops:
                    if op["@code"]==201:
                        mode,dest,*other=op["@parameters"]
                        self.assertEqual(mode,0)
                        self.assertIn(dest,ids.values())
                        self.assertIn(other[-2],(2,4,6,8))
                        all_edges.add((mid,dest))
                        if ops[0]["@code"]==111:
                            checks[name,dest]=ops[0]["@parameters"]
        self.assertEqual(len(all_edges),26)
        self.assertTrue(all((dst,src) in all_edges for src,dst in all_edges))
        self.assertEqual(checks[("SANTALUNE",ids["R04"])],[12,b"BlueKalosPostViola.r04_open?"])
        self.assertNotIn(("R04",ids["SANTALUNE"]),checks)
        self.assertEqual([row[0] for row in rows if row[0]!="W"],[op for op,_ in q.FLOW])

    def test_symbolic_transfers_and_guard(self):
        self.verify(structural_sheets())

    @unittest.skipUnless(os.environ.get("KALOS_AUTHOR_QA"),"canonical private donor unavailable")
    def test_actual_donor(self):
        owner=Path(os.environ["KALOS_AUTHOR_QA"]).resolve(strict=True)
        native=q.loads(q.read(owner,"Data/Tilesets.rxdata"))
        self.verify({r:q.native_role(owner,r,int(r),native)[0] for r in ("5","7")},274)
