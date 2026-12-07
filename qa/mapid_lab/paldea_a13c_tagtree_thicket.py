"""A13c original dry-side Tagtree Thicket woodland; no actors or paired seams."""
from collections import deque
import json
import unittest

import paldea_artazon as art
import paldea_a08a_medali_eatery_exterior as models
import paldea_a13b_east_three_quarry as east

cabo=art.cabo
W,H=59,42
BOX=models.box
STONE,CAP=art.STONE,art.CAP
TREE=art.STAMPS["tree"]
WATER=96
QUARRY_SHA="5e4485867a7539e931c9753d5f1a1a60b0b0ce5191cd9cdc2e4388ccba0da5b1"
ISLAND_MARK=(49,20)
CAPS={"south_cap":{(x,41) for x in (7,8,9)},"north_cap":{(x,0) for x in (34,35,36)}}
MARKS={"south":(8,40),"low_glade":(16,29),"fork":(24,24),"bank_look":(43,26),
       "high_glade":(35,11),"north":(35,1),"deep_west":(8,11)}
LOW=east.ellipse(16,29,8,6)
HIGH=east.ellipse(35,11,8,6)
ROAD=(BOX((7,9,33,40))|BOX((8,14,32,34))|BOX((20,25,23,27))|BOX((23,25,18,24))|
      BOX((23,31,17,19))|BOX((29,31,13,18))|BOX((34,36,1,7))|BOX((24,41,24,26))|
      BOX((38,43,25,28))|BOX((6,20,10,12))|BOX((18,20,11,20))|BOX((18,24,18,20)))
PUBLIC=LOW|HIGH|ROAD
# Closed shoreline bends around the dry bank. The far-bank shelf has no usable entry.
STREAM={(x,y) for x,y in BOX((44,55,1,40)) if (45 if y<13 else 44 if y<29 else 46)<=x<=47}
SHELF=east.ellipse(51,20,3,8)
# Tree pixels are unmodified Kanto tiles. Beside six trunks, original 3-tile
# orthogonal markers use Kanto path/grass palette in distinct permutations.
STAMP_AT=((11,33),(17,25),(26,20),(30,10),(39,10),(33,21),(10,7),(12,17),(27,5),(39,31),
          (19,35),(5,23),(7,15),(33,32),(27,30),(16,4),(40,3),(50,3),(12,21))
CANOPY={(x+i,y+j):t for x,y in STAMP_AT for j,row in enumerate(TREE) for i,t in enumerate(row)}
TAGS=(
    (((13,32),(14,32),(14,31)),(652,653,654)),
    (((16,28),(17,28),(17,29)),(653,655,652)),
    (((25,18),(26,18),(26,19)),(654,652,655)),
    (((31,13),(32,13),(32,14)),(655,654,653)),
    (((38,10),(38,11),(37,11)),(652,655,654)),
    (((34,24),(35,24),(35,25)),(654,653,652)),
)
DETAIL={xy:t for coords,tiles in TAGS for xy,t in zip(coords,tiles)}
ALL=BOX((0,W-1,0,H-1))


def at(q):
    return q[0]+W*q[1]


def geometry():
    land,mid,high=[[0]*(W*H) for _ in range(3)]
    ends=set().union(*CAPS.values())
    cabo.need(not (PUBLIC&STREAM or PUBLIC&SHELF or STREAM&SHELF) and not ends&(PUBLIC|STREAM|SHELF)
              and set(DETAIL)<=PUBLIC-set(CANOPY) and len(CANOPY)==9*len(STAMP_AT)
              and not set(CANOPY)&(STREAM|SHELF|ends),"forest stamp overlaps trail marker or shoreline")
    for x,y in ALL:
        q=x,y
        n=at(q)
        ground=art.DIRT if q in ROAD else (385,386,387,388,389)
        land[n]=WATER if q in STREAM else DETAIL.get(q,ground[(x+3*y+x*y)%len(ground)])
        mid[n]=CANOPY.get(q,CAP if q in ends else 0 if q in PUBLIC|SHELF|STREAM else STONE)
    return land,mid,high


def verify(planes,receipt,wet):
    cabo.need(len(planes)==3 and all(len(l)==W*H for l in planes),"malformed forest")
    land,mid,high=planes
    p={int(k):v for k,v in receipt["passage"].items()}
    z={int(k):v for k,v in receipt["priority"].items()}
    cabo.need(receipt["palette_id"]==wet["palette_slot"]==1 and wet["palette_name"]=="Outside"
              and receipt["table_sha256"]==cabo.TABLE_HASHES and wet["pass_table_sha256"]==cabo.TABLE_HASHES["@passages"]
              and wet["used_passage_nibbles"][str(WATER)]==15,"unproven Kanto palette")
    p[WATER]=15
    trunk_tiles=set(CANOPY.values())
    cabo.need(all(v==WATER or (v in p and p[v]==z[v]==0) for v in land)
              and all(v in trunk_tiles|{0,STONE,CAP} for v in mid)
              and all(p[v]==15 for v in trunk_tiles|{STONE,CAP}) and not any(high),"unexpected Outside tile")

    def step(q,mask):
        return 0<=q[0]<W and 0<=q[1]<H and all(not a[at(q)] or not p[a[at(q)]]&mask for a in planes)

    def flood(seed,omit=frozenset()):
        cabo.need(step(seed,15) and seed not in omit,"blocked forest landmark")
        got={seed:0}
        todo=deque([seed])
        while todo:
            a=todo.popleft()
            for dx,dy,d,e in cabo.DIR:
                b=a[0]+dx,a[1]+dy
                if b not in got and b not in omit and step(a,d) and step(b,e):
                    got[b]=got[a]+1
                    todo.append(b)
        return got

    cabo.need(all(mid[at(q)]==CAP and not step(q,15) for q in set().union(*CAPS.values())),"opened forest cap")
    cabo.need({q for q in ALL if land[at(q)]==WATER}==STREAM and all(not step(q,15) for q in STREAM),
              "changed impassable riverbank")
    cabo.need(all(mid[at(q)]==t for q,t in CANOPY.items()),"changed authored tree stand")
    cabo.need(all(land[at(q)]==v and step(q,15) for q,v in DETAIL.items()),"changed dry marker")
    first,last=MARKS["south"],MARKS["north"]
    surface=flood(first)
    far=flood(ISLAND_MARK)
    cabo.need(set(surface)==PUBLIC-set(CANOPY) and set(far)==SHELF,"lost glade or opened far-bank shortcut")
    cabo.need(all(not any(step(q,d) for d in (1,2,4,8)) for q in ALL-set(surface)-SHELF),"opened stray exit")
    cabo.need(all(q in surface and flood(q)[first]==surface[q] for q in MARKS.values())
              and all(q in surface for q in DETAIL)
              and last not in flood(first,BOX((34,36,3,3))),"missing two-way trail or northern bypass")
    return len(surface),len(far),surface[last],flood(last)[first],surface[MARKS["bank_look"]]


def receipt():
    return cabo.json_read(models.PALETTE),cabo.json_read(cabo.HERE/"paldea_lighthouse_palette_receipt.json")


def proof():
    east.own(cabo.json_read(cabo.HERE/"extended_registry.json"),cabo.json_read(cabo.HERE/"paldea_lab_candidate.json"))
    old=east.proof()
    cabo.need(old["geometry_sha256"]==QUARRY_SHA and old["transfers"]==old["events"]==0,"quarry baseline changed")
    g=geometry()
    public,far,forward,back,bank=verify(g,*receipt())
    blob=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(blob).attrs
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and cabo.table(m["@data"],3,W,H,3)==tuple(v for l in g for v in l)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs")),
              "round-trip added runtime contents")
    return {"tagtree_reference_only":8038,"east_three_unlinked_reference":8023,"size":[W,H],
            "connected_dry_cells":public,"isolated_far_bank_cells":far,"river_cells":len(STREAM),
            "south_to_north_steps":forward,"north_to_south_steps":back,"south_to_bank_steps":bank,
            "authored_tree_stamps":len(STAMP_AT),"pattern_marks":len(TAGS),"glades":2,"sealed_caps":len(CAPS),
            "quarry_geometry_sha_unchanged":QUARRY_SHA,"geometry_sha256":cabo.sha(blob),
            "allocations":0,"actors":0,"events":0,"transfers":0,"files_written":0,"installed":False}


class Tagtree(unittest.TestCase):
    def mutate(self,layer,q,value,error):
        g=geometry()
        g[layer][at(q)]=value
        with self.assertRaisesRegex(ValueError,error):
            verify(g,*receipt())

    def test_proof(self):
        a=proof()
        self.assertEqual(a,proof())
        self.assertEqual(a["south_to_north_steps"],a["north_to_south_steps"])
        self.assertGreater(a["connected_dry_cells"],390)
        self.assertGreater(a["isolated_far_bank_cells"],50)
        self.assertEqual(a["transfers"],0)

    def test_south_cap(self):
        self.mutate(1,(8,41),0,"forest cap")

    def test_north_cap(self):
        self.mutate(1,(35,0),0,"forest cap")

    def test_no_river_crossing(self):
        self.mutate(0,(44,26),385,"riverbank")

    def test_no_decor_marker_collision(self):
        self.mutate(1,(32,14),STONE,"dry marker")

    def test_no_unmarked_canopy_gap(self):
        self.mutate(1,(12,22),0,"tree stand")

    def test_closed_far_bank(self):
        self.mutate(1,(48,26),0,"stray exit|far-bank shortcut")


if __name__=="__main__":
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tagtree))
    if not result.wasSuccessful() or result.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A13C_TAGTREE_DRY_WOOD_OK "+json.dumps(proof(),sort_keys=True))
