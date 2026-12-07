"""A13i original sandy cove of South Five; Secluded Beach landmark only."""
from collections import deque
import json
import unittest

import paldea_artazon as art
import paldea_a08a_medali_eatery_exterior as model
import paldea_a13b_east_three_quarry as forms
import paldea_a13c_tagtree_thicket as palette
import paldea_a13h_south_five_wetland as marsh

cabo=art.cabo
BOX=model.box
OVA=forms.ellipse
W,H=65,43
SEA=96
SAND=cabo.LAND["sand"]
STONE,CAP=art.STONE,art.CAP
MARSH_SHA="1a507ee42d54c20bcca96c1412f82de50cf08c792e41f5cb37a0eb059a9209e0"
CAPS={(0,y) for y in (10,11,12)}
MARKS={"inland":(1,11),"overlook":(33,11),"dry_switchback":(16,21),"sand_landing":(25,28),
       "scenic_sign_location_only":(32,26),"south_shore":(33,34),"east_shore":(46,34),
       "north_shore":(48,21)}
UPLAND=BOX((1,35,9,13))|OVA(24,10,11,5)
SHAPE=(BOX((14,17,12,21))|BOX((16,23,19,22))|BOX((20,23,20,26))|
       BOX((20,28,24,28)))
BEACH=OVA(39,29,13,9)|BOX((25,34,25,31))|BOX((44,50,19,24))
FOOT=UPLAND|SHAPE|BEACH
# Authored, inert cliff toe divides accessible high and low ground; no slope
# ability or exact in-game silhouette is inferred.
CLIFF={(x,15) for x in range(19,35)}|{(34,y) for y in range(12,18)}|{(x,17) for x in range(35,41)}
CHANNEL=(BOX((14,63,38,41))|BOX((51,63,9,38))|BOX((40,62,36,39))|BOX((48,56,30,38)))-FOOT-CLIFF
CLEAN=FOOT-CLIFF
SAND_AREA=(BEACH|BOX((22,28,25,28)))-CLIFF
PALETTE_CUT=BOX((14,17,17,17))
ALL=BOX((0,W-1,0,H-1))


def ix(q):
    return q[0]+W*q[1]


def geometry():
    lo,mid,hi=[[0]*(W*H) for _ in range(3)]
    cabo.need(not CLEAN&(CAPS|CHANNEL) and SAND_AREA<=CLEAN and CLIFF.isdisjoint(CHANNEL),
              "cliff, beach and sea overlap")
    for x,y in ALL:
        q=x,y
        i=ix(q)
        kind=SAND if q in SAND_AREA else art.DIRT if q in SHAPE else (385,386,387,388,389)
        lo[i]=SEA if q in CHANNEL else kind[(x+3*y+x*y)%len(kind)]
        mid[i]=CAP if q in CAPS else STONE if q in CLIFF or q not in CLEAN|CHANNEL else 0
    return lo,mid,hi


def verify(g,land,water,sand):
    cabo.need(len(g)==3 and all(len(a)==W*H for a in g),"malformed cove terrain")
    lo,mid,hi=g
    p={int(k):v for k,v in land["passage"].items()}
    z={int(k):v for k,v in land["priority"].items()}
    cabo.need(land["palette_id"]==water["palette_slot"]==sand["palette_id"]==1
              and land["table_sha256"]==cabo.TABLE_HASHES and water["palette_name"]=="Outside"
              and water["pass_table_sha256"]==sand["passages_table_sha256"]==cabo.TABLE_HASHES["@passages"]
              and sand["priorities_table_sha256"]==cabo.TABLE_HASHES["@priorities"]
              and water["used_passage_nibbles"][str(SEA)]==15
              and all(sand["passage"][str(k)]==0 for k in SAND),"unverified Kanto sand or sea receipt")
    p.update({k:0 for k in SAND})
    p[SEA]=15
    cabo.need(all(v in (SEA,*SAND) or (v in z and p[v]==z[v]==0) for v in lo)
              and all(v in (0,CAP,STONE) for v in mid) and (p[CAP],p[STONE])==(15,15)
              and not any(hi),"unaudited cove tile")

    def cell(q,bit):
        return 0<=q[0]<W and 0<=q[1]<H and not any(t and p[t]&bit for t in (plane[ix(q)] for plane in g))

    def reach(q,exclude=frozenset()):
        cabo.need(cell(q,15) and q not in exclude,"closed viewing point")
        seen={q:0}
        todo=deque([q])
        while todo:
            a=todo.popleft()
            for dx,dy,d,e in cabo.DIR:
                b=a[0]+dx,a[1]+dy
                if b not in seen and b not in exclude and cell(a,d) and cell(b,e):
                    seen[b]=seen[a]+1
                    todo.append(b)
        return seen

    cabo.need(all(mid[ix(k)]==CAP and not cell(k,15) for k in CAPS),"opened cove cap")
    cabo.need(all(mid[ix(k)]==STONE and not cell(k,15) for k in CLIFF),"opened cliff bypass")
    cabo.need({q for q in ALL if lo[ix(q)]==SEA}==CHANNEL and all(not cell(q,15) for q in CHANNEL),
              "changed sea or crossed water")
    cabo.need({q for q in ALL if lo[ix(q)] in SAND}==SAND_AREA and all(cell(q,15) for q in SAND_AREA),
              "lost native sand strip")
    cabo.need(all(not any(cell(q,k) for k in (1,2,4,8)) for q in ALL-CLEAN),"opened unverified cove edge")
    inland=MARKS["inland"]
    seen=reach(inland)
    cabo.need(set(seen)==CLEAN and all(q in seen and reach(q)[inland]==seen[q] for q in MARKS.values()),
              "separated walkable beach or unsafe return")
    cabo.need(MARKS["north_shore"] not in reach(inland,PALETTE_CUT)
              and MARKS["overlook"] in reach(inland,PALETTE_CUT),"sand arrival gains unsupported slope shortcut")
    return len(seen),seen[MARKS["scenic_sign_location_only"]],seen[MARKS["overlook"]],seen[MARKS["north_shore"]]


def receipts():
    return (*palette.receipt(),cabo.json_read(cabo.HERE/"paldea_area_three_palette_receipt.json"))


def proof():
    old=marsh.proof()  # validates P05 and neighbors remain reserved (no separate sight ID).
    cabo.need(old["geometry_sha256"]==MARSH_SHA and old["transfers"]==0,"South Five marsh bytes changed")
    g=geometry()
    cells,sign,over,shore=verify(g,*receipts())
    blob=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(blob).attrs
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(m["@data"],3,W,H,3)==tuple(v for l in g for v in l),"round-trip changed cove")
    return {"parent_reference_only":8016,"separate_sight_id":False,"size":[W,H],"walkable_dry_cells":cells,
            "native_sand_tiles":len(SAND_AREA),"nonwalkable_cliff_tiles":len(CLIFF),"wet_tiles":len(CHANNEL),
            "inland_to_scenic_marker_steps":sign,"inland_to_overlook_steps":over,"inland_to_north_shore_steps":shore,
            "dry_landmarks":len(MARKS),"closed_caps":1,"marsh_geometry_sha_unchanged":MARSH_SHA,
            "geometry_sha256":cabo.sha(blob),"touched_map_ids":0,"transfers":0,"events":0,"actors":0,
            "fast_travel":False,"surf":False,"files_written":0,"installed":False}


class Cove(unittest.TestCase):
    def mutate(self,l,q,v,error):
        g=geometry()
        g[l][ix(q)]=v
        with self.assertRaisesRegex(ValueError,error):
            verify(g,*receipts())

    def test_distinct_cove_with_native_sand(self):
        p=proof()
        self.assertEqual(p,proof())
        self.assertGreater(p["native_sand_tiles"],300)
        self.assertGreater(p["wet_tiles"],450)
        self.assertFalse(p["fast_travel"])

    def test_inland_approach_stays_closed(self):
        self.mutate(1,(0,11),0,"opened cove cap")

    def test_no_cliff_drop(self):
        self.mutate(1,(28,15),0,"opened cliff bypass")

    def test_no_surf_or_bridge(self):
        self.mutate(0,(56,32),385,"changed sea")

    def test_a_road_is_not_native_sand(self):
        self.mutate(0,MARKS["scenic_sign_location_only"],484,"lost native sand strip")

    def test_no_open_outer_edge(self):
        self.mutate(1,(64,42),0,"unverified cove edge")

    def test_receipt_rejects_changed_kanto_values(self):
        land,water,sand=receipts()
        sand["passage"][str(SAND[0])]=15
        with self.assertRaisesRegex(ValueError,"unverified Kanto sand"):
            verify(geometry(),land,water,sand)


if __name__=="__main__":
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Cove))
    if not r.wasSuccessful() or r.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A13I_SECLUDED_BEACH_OK "+json.dumps(proof(),sort_keys=True))
