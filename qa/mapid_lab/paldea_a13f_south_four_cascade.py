"""A13f dry South Four hillside fork, with separate nontraversable water terraces."""
from collections import deque
import json
import unittest

import paldea_artazon as art
import paldea_a08a_medali_eatery_exterior as model
import paldea_a13b_east_three_quarry as forms
import paldea_a13c_tagtree_thicket as palette
import paldea_a13d_dalizapa_shelter as dalizapa

cabo=art.cabo
BOX=model.box
OVAL=forms.ellipse
W,H=64,43
STONE,CAP=art.STONE,art.CAP
WATER=96
TREE=art.STAMPS["tree"]
DALI_SHA="e2305b4dadb7d981993cd4e2f0c5e6743c698af49fe9daa3b856411d6f72776c"
OWNERS=(("province_04",8015,"P04","South Province (Area Four)"),
        ("province_01",8012,"P01","South Province (Area One)"),
        ("province_06",8017,"P06","South Province (Area Six)"))
# Each region-facing end is a candidate approach only, not a paired crossing.
CAPS={"west":{(0,y) for y in range(32,35)},"north":{(x,0) for x in range(18,21)}}
MARKS={"west":(1,33),"north":(19,1),"fork":(19,23),"upper_look":(42,14),"lower_look":(39,30),
       "pond_rim":(33,17),"switchback":(10,31),"watch_ledge":(24,8)}
UPPER=OVAL(33,21,5,3)
MIDDLE=OVAL(52,24,4,3)
LOWER=OVAL(54,36,5,3)
# Water fades behind rim tiles in this small authored abstraction; actual
# falls are not mapped in, and the three surfaces must never connect for traversal.
RUNNEL=BOX((37,40,20,21)) | BOX((40,41,21,23))
POOLS=UPPER|RUNNEL|MIDDLE|LOWER
MID_RIM=OVAL(52,24,8,5)
LOW_RIM=OVAL(54,36,8,5)
UPPER_ARM=(BOX((19,27,19,22))|BOX((25,29,14,20))|BOX((28,42,13,17)))
LOWER_ARM=(BOX((18,24,24,30))|BOX((24,39,28,32)))
SPINE=(BOX((1,12,32,35))|BOX((8,12,28,33))|BOX((10,17,28,31))|BOX((14,17,22,28))|
       BOX((14,20,21,24))|BOX((17,20,1,22))|BOX((20,27,7,9)))
MEADOW=OVAL(23,22,8,7)
FLOOR=(UPPER_ARM|LOWER_ARM|SPINE|MEADOW)-POOLS
TREE_AT=((25,21),(18,15),(30,13),(35,29),(7,32),(25,7))
TREES={(x+i,y+j):v for x,y in TREE_AT for j,row in enumerate(TREE) for i,v in enumerate(row)}
HIGH_DRY=FLOOR-set(TREES)
MID_DRY=MID_RIM-MIDDLE
LOW_DRY=LOW_RIM-LOWER
ALL=BOX((0,W-1,0,H-1))


def index(q):
    return q[0]+q[1]*W


def geometry():
    lo,mid,high=[[0]*(W*H) for _ in range(3)]
    caps=set().union(*CAPS.values())
    dry=HIGH_DRY|MID_DRY|LOW_DRY
    cabo.need(len(dry)==len(HIGH_DRY)+len(MID_DRY)+len(LOW_DRY)
              and not dry&(POOLS|caps) and not set(TREES)&(POOLS|caps)
              and len(TREES)==9*len(TREE_AT),"overlapping dry contour or canopy")
    for x,y in ALL:
        q=x,y
        at=index(q)
        material=art.DIRT if q in SPINE else (385,386,387,388,389)
        lo[at]=WATER if q in POOLS else material[(x+3*y+x*y)%len(material)]
        mid[at]=TREES.get(q,CAP if q in caps else 0 if q in dry|POOLS else STONE)
    return lo,mid,high


def verify(g,r,w):
    cabo.need(len(g)==3 and all(len(p)==W*H for p in g),"malformed South Four terraces")
    lo,mid,hi=g
    p={int(k):v for k,v in r["passage"].items()}
    pr={int(k):v for k,v in r["priority"].items()}
    trees=set(TREES.values())
    cabo.need(r["palette_id"]==w["palette_slot"]==1 and r["table_sha256"]==cabo.TABLE_HASHES
              and w["palette_name"]=="Outside" and w["pass_table_sha256"]==cabo.TABLE_HASHES["@passages"]
              and w["used_passage_nibbles"][str(WATER)]==15,"unverified native palette")
    p[WATER]=15
    cabo.need(all(v==WATER or (v in p and p[v]==pr[v]==0) for v in lo)
              and all(v in {0,STONE,CAP}|trees for v in mid)
              and all(p[v]==15 for v in trees|{STONE,CAP}) and not any(hi),"unreviewed Kanto South Four tile")

    def walk(q,mask):
        return 0<=q[0]<W and 0<=q[1]<H and not any(v and p[v]&mask for v in (l[index(q)] for l in g))

    def visit(q,omit=frozenset()):
        cabo.need(walk(q,15) and q not in omit,"blocked South Four landmark")
        seen={q:0}
        todo=deque([q])
        while todo:
            a=todo.popleft()
            for dx,dy,d,e in cabo.DIR:
                b=a[0]+dx,a[1]+dy
                if b not in seen and b not in omit and walk(a,d) and walk(b,e):
                    seen[b]=seen[a]+1
                    todo.append(b)
        return seen

    cabo.need(all(mid[index(q)]==CAP and not walk(q,15) for q in set().union(*CAPS.values())),"opened unpaired Area Four cap")
    cabo.need({q for q in ALL if lo[index(q)]==WATER}==POOLS and all(not walk(q,15) for q in POOLS),
              "opened or changed water")
    remaining=set(POOLS)
    wet_components=[]
    while remaining:
        wave=[remaining.pop()]
        for x,y in wave:
            for q in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
                if q in remaining:
                    remaining.remove(q)
                    wave.append(q)
        wet_components.append(frozenset(wave))
    cabo.need(set(wet_components)=={frozenset(UPPER|RUNNEL),frozenset(MIDDLE),frozenset(LOWER)},
              "joined water contour")
    cabo.need(all(mid[index(q)]==v and not walk(q,15) for q,v in TREES.items()),"changed tree footprint")
    west=MARKS["west"]
    shelf=visit(west)
    cabo.need(set(shelf)==HIGH_DRY and set(visit((52,28)))==MID_DRY and set(visit((54,40)))==LOW_DRY,
              "broken public contour or connected lower ledge")
    cabo.need(all(not any(walk(q,b) for b in (1,2,4,8)) for q in ALL-HIGH_DRY-MID_DRY-LOW_DRY),
              "unassessed contour connection")
    cabo.need(all(q in shelf and visit(q)[west]==shelf[q] for q in MARKS.values()),"inaccessible or irreversible lookout")
    cabo.need(MARKS["upper_look"] not in visit(west,BOX((32,32,13,17)))
              and MARKS["lower_look"] not in visit(west,BOX((34,34,28,32))),"unexpected lookout bypass")
    return len(shelf),shelf[MARKS["north"]],shelf[MARKS["upper_look"]],shelf[MARKS["lower_look"]]


def ownership():
    r=cabo.json_read(cabo.HERE/"extended_registry.json")
    cat=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
    owners=cabo.validate(r)
    cabo.need(cat["owner"]=="paldea","wrong candidate owner")
    for slug,n,code,name in OWNERS:
        key="paldea:sv:"+slug
        row=r["maps"].get(key,{})
        expected={"key":key,"id":n,"name":name,"source_code":code,"state":"reference_only"}
        cabo.need(owners.get(n)==key and (row.get("owner"),row.get("state"),row.get("evidence"))
                  ==("paldea","reserved",cabo.PLAN)
                  and [q for q in cat["maps"] if q["id"]==n or q["key"]==key]==[expected],
                  "changed South Four or neighbor reservation")


def proof():
    ownership()
    q=dalizapa.proof()
    cabo.need(q["geometry_sha256"]==DALI_SHA and q["transfers"]==0,"Dalizapa baseline changed")
    g=geometry()
    cells,north,upper,lower=verify(g,*palette.receipt())
    blob=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(blob).attrs
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and cabo.table(m["@data"],3,W,H,3)==tuple(v for l in g for v in l)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs")),
              "round-trip altered contour or activated a runtime feature")
    return {"south_four_reference_only":8015,"unlinked_references":[8012,8017],"size":[W,H],
            "public_dry_cells":cells,"middle_isolated_dry_cells":len(MID_DRY),"lower_isolated_dry_cells":len(LOW_DRY),
            "wet_cells":len(POOLS),"separate_water_surfaces":3,"tree_stamps":len(TREE_AT),
            "west_to_north_steps":north,"west_to_upper_look_steps":upper,"west_to_lower_look_steps":lower,
            "landmarks":len(MARKS),"closed_caps":len(CAPS),"dalizapa_sha_unchanged":DALI_SHA,
            "geometry_sha256":cabo.sha(blob),"allocations":0,"actors":0,"events":0,"transfers":0,
            "files_written":0,"installed":False}


class SouthFour(unittest.TestCase):
    def mutate(self,layer,q,value,error):
        g=geometry()
        g[layer][index(q)]=value
        with self.assertRaisesRegex(ValueError,error):
            verify(g,*palette.receipt())

    def test_original_landscape(self):
        a=proof()
        self.assertEqual(a,proof())
        self.assertGreater(a["public_dry_cells"],400)
        self.assertEqual((a["closed_caps"],a["separate_water_surfaces"]),(2,3))

    def test_no_cross_area_route(self):
        self.mutate(1,(0,33),0,"unpaired Area Four cap")
        self.mutate(1,(19,0),0,"unpaired Area Four cap")

    def test_no_water_as_bridge(self):
        self.mutate(0,(33,21),385,"changed water")

    def test_no_side_path_to_lower_terraces(self):
        self.mutate(1,(52,30),0,"connected lower ledge")

    def test_no_stray_corner_opening(self):
        self.mutate(1,(63,42),0,"unassessed contour connection")

    def test_canopy_stamp_no_shortcut_or_loss(self):
        self.mutate(1,(18,15),0,"tree footprint")

    def test_no_palette_swap(self):
        self.mutate(0,MARKS["west"],4400,"unreviewed Kanto")


if __name__=="__main__":
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(SouthFour))
    if not r.wasSuccessful() or r.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A13F_SOUTH_FOUR_CASCADE_OK "+json.dumps(proof(),sort_keys=True))
