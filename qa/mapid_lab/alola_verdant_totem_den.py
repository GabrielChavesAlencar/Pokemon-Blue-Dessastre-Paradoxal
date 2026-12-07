"""Author the unmounted Verdant Totem Den clearing using Kanto's original Caves palette."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import unittest

import alola_verdant_trial_gallery as cave

SIZE = (37,26)
RETURN, PEDESTAL, INTERACT, ARRIVAL = (18,25), (18,7), (18,8), (18,24)
APRON = {(x,y) for x in range(14,23) for y in range(8,13)}
SHELVES = {
    "west": {(x,y) for x in range(9,14) for y in range(13,16)},
    "east": {(x,y) for x in range(23,28) for y in range(13,16)},
}
TILES = {"#":494, "r":557, "s":565, ".":610, "p":494}
FLOOR = {610}
PRECEDING_DIGEST = "5560634ae43eb13ae940aa650c71056e68a442966cbd1bf6c72fde93d8f979a0"
# A distinct dry arena canvased in three tiers. Source entrance is still a cap,
# and the only interaction location is a geometry marker, not an event.
MEADOW = (
    (4,7,13,23), (8,12,8,28), (13,16,6,30), (17,19,10,26), (20,24,16,20)
)
GARDEN = {(8,9),(9,9),(8,10),(28,9),(27,9),(28,10),(12,16),(24,16),(6,14),(30,14)}


def write_terrain():
    w,h = SIZE
    rows = [["#"] * w for _ in range(h)]
    for y0,y1,x0,x1 in MEADOW:
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                rows[y][x]="."
    for x,y in set().union(*SHELVES.values()):
        rows[y][x]="s"
    for x,y in GARDEN:
        rows[y][x]="r"
    rows[PEDESTAL[1]][PEDESTAL[0]]="p"
    return ["".join(row) for row in rows]


def read_geometry(rows):
    w,h = SIZE
    need = cave.need
    need(len(rows)==h and all(len(row)==w and set(row)<=TILES.keys() for row in rows), "bad clearing rows")
    tile = lambda p: rows[p[1]][p[0]]
    allp={(x,y) for x in range(w) for y in range(h)}
    floor={p for p in allp if tile(p)=="."}
    need(all(tile((x,y))=="#" for x,y in allp if x in (0,w-1) or y in (0,h-1)),
         "arena border opened")
    need({p for p in allp if tile(p)=="p"}=={PEDESTAL} and
         (INTERACT[0],INTERACT[1]-1)==PEDESTAL and INTERACT in APRON and APRON<=floor,
         "pedestal and unobstructed presentation apron")
    need({p for p in allp if tile(p)=="s"}==set().union(*SHELVES.values()) and
         {p for p in allp if tile(p)=="r"}==GARDEN, "side shelves or rocks moved")
    seen=cave.distances(ARRIVAL,floor)
    need(set(seen)==floor and INTERACT in seen,"a dry ledge is isolated")
    reverse=cave.distances(INTERACT,floor)
    # Allow enough walking room around either shelf while the pedestal itself remains solid.
    left=cave.distances(ARRIVAL,{p for p in floor if p[0] <= 18})
    right=cave.distances(ARRIVAL,{p for p in floor if p[0] >= 18})
    need((7,14) in left and (29,14) in right and
         INTERACT in left and INTERACT in right and seen[INTERACT]==reverse[ARRIVAL],
         "one of the two circulation lanes has closed")
    cells=[TILES[c] for row in rows for c in row]+[0]*(2*w*h)
    return cells,floor,seen[INTERACT],left[(7,14)],right[(29,14)]


def receipt(rows, tables=None):
    need=cave.need
    cells,floor,steps,left,right=read_geometry(rows)
    if tables is not None:
        p,o,t=tables
        ids=set(TILES.values())
        need({i for i in ids if (p[i],o[i],t[i])==(0,0,0)}==FLOOR and
             all((p[i],o[i],t[i])==cave.ROLES[i] for i in ids), "arena palette differs from pinned Kanto")
        need(cave.dry_cells(*SIZE,cells,p)==floor,"native collision table disagrees with floor")
    cave_doc=json.loads(cave.LAYOUT.read_text(encoding="utf-8"))
    previous=cave.compile_preview(cave_doc,tables)
    need(previous["sha256"]==PRECEDING_DIGEST and previous["catalog_reference"]==6032,
         "the existing separate trial gallery changed")
    raw=cave.map_bytes(*SIZE,cells,6)
    m=cave.loads(raw)
    a=m.attrs
    need(m.name=="RPG::Map" and (a["@width"],a["@height"])==SIZE and a["@tileset_id"]==6 and
         cave.table_values(a["@data"])[1]==tuple(cells) and not a["@events"] and not a["@encounter_list"] and
         not a["@autoplay_bgm"] and not a["@autoplay_bgs"],"serialization added gameplay or changed geometry")
    return {"geometry":"distinct_totem_den_reference_not_registered","parent_reference":6032,
            "size":SIZE,"connected_dry":len(floor),"entry_to_pedestal_roundtrip":[steps,steps],
            "side_lane_landmarks_steps":[left,right],"clear_presentation_cells":len(APRON),
            "terrain_shelf_cells":sum(map(len,SHELVES.values())),
            "palette_cells_audited":SIZE[0]*SIZE[1] if tables else 0,
            "sha256":sha256(raw).hexdigest(),"gallery_preserved":True,"events":0,"transfers":0,
            "new_ids":0,"battles":0,"rewards":0,"files_written":0,"installed":False,"native":False}


class TerrainTests(unittest.TestCase):
    def setUp(self):
        self.rows=write_terrain()

    def change(self,p,c):
        x,y=p
        self.rows[y]=self.rows[y][:x]+c+self.rows[y][x+1:]

    def test_render_and_roundtrip(self):
        out=receipt(self.rows)
        self.assertEqual(out["entry_to_pedestal_roundtrip"],[16,16])
        self.assertGreater(out["connected_dry"],300)
        self.assertEqual(out["side_lane_landmarks_steps"][0],out["side_lane_landmarks_steps"][1])
        self.assertEqual(out["clear_presentation_cells"],45)
        self.assertTrue(out["gallery_preserved"])
        self.assertFalse(out["installed"] or out["events"] or out["transfers"] or out["new_ids"])

    def test_reject_blocking_presentation_floor(self):
        self.change((14,10),"#")
        with self.assertRaisesRegex(ValueError,"presentation"):
            read_geometry(self.rows)

    def test_reject_disconnected_floor(self):
        self.change((3,3),".")
        with self.assertRaisesRegex(ValueError,"isolated"):
            read_geometry(self.rows)

    def test_reject_open_return_and_shifted_pedestal(self):
        self.change(RETURN,".")
        with self.assertRaisesRegex(ValueError,"border"):
            read_geometry(self.rows)
        self.rows=write_terrain()
        self.change(PEDESTAL,".")
        self.change((19,7),"p")
        with self.assertRaisesRegex(ValueError,"pedestal"):
            read_geometry(self.rows)

    def test_no_synthetic_palette_claim(self):
        with self.assertRaisesRegex(ValueError,"pinned Kanto"):
            receipt(self.rows,[[0]*611 for _ in range(3)])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frlg",type=Path)
    p.add_argument("--self-test",action="store_true")
    args=p.parse_args()
    cave.read_plan()
    if args.self_test and not unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(TerrainTests)).wasSuccessful():
        raise SystemExit(1)
    print("MAPID_ALOLA_VERDANT_TOTEM_DEN_ARENA_OK "+json.dumps(
        receipt(write_terrain(),cave.verified_native_tables(args.frlg) if args.frlg else None),sort_keys=True))
