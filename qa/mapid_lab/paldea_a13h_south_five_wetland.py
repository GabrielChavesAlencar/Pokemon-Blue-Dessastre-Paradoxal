"""A13h South Five marsh edge. One dry walk, two sealed dry islands and no crossing."""
from collections import deque
import json
import unittest

import paldea_artazon as art
import paldea_a08a_medali_eatery_exterior as model
import paldea_a13b_east_three_quarry as shapes
import paldea_a13c_tagtree_thicket as palette
import paldea_a13f_south_four_cascade as four

cabo=art.cabo
BOX=model.box
OVAL=shapes.ellipse
W,H=67,41
CAP,STONE=art.CAP,art.STONE
MARSH=96
TREE=art.STAMPS["tree"]
FOUR_SHA="205e7dd38d2a731dd09a2b717541618de0154a408fc69b16061de170f73b88f8"
ROSTER=(("province_05",8016,"P05","South Province (Area Five)"),
        ("province_01",8012,"P01","South Province (Area One)"),
        ("province_03",8014,"P03","South Province (Area Three)"))
CAPS={"west":{(0,y) for y in (31,32,33)},"north":{(x,0) for x in (19,20,21)}}
MARKS={"west":(1,32),"north":(20,1),"bend":(15,12),"upper_tip":(40,10),
       "lower_tip":(39,27),"marsh_recess":(25,18),"lower_bank":(29,34),"dry_meadow":(12,24)}
PATH=(BOX((1,13,30,34))|BOX((10,15,15,34))|BOX((13,23,11,17))|BOX((18,22,1,12)))
BASIN_BEND=OVAL(18,24,12,12)|OVAL(22,13,9,6)
UPPER_ARM=BOX((26,34,10,14))|BOX((32,40,8,11))
LOWER_ARM=BOX((27,35,23,29))|BOX((34,39,25,29))|BOX((22,29,30,35))
MAIN=PATH|BASIN_BEND|UPPER_ARM|LOWER_ARM
ISLET=OVAL(47,19,5,7)
FAR=OVAL(59,29,5,7)|BOX((58,62,29,35))
ALL=BOX((0,W-1,0,H-1))
CHANGES=((1,9,30),(10,17,28),(18,24,28),(25,31,31),(32,39,30))
# Continuous meandering water is distinct from South 4's split terraces.
MIRE={(x,y) for low,high,west in CHANGES for x,y in BOX((west,64,low,high))}-(MAIN|ISLET|FAR)
TREE_AT=((26,11),(20,16),(15,26),(28,25),(9,21),(33,25),(22,32),(46,17),(58,28))
TREES={(x+i,y+j):tile for x,y in TREE_AT for j,row in enumerate(TREE) for i,tile in enumerate(row)}
BANK={q for q in MAIN if (q[0]+1,q[1]) in MIRE or (q[0],q[1]+1) in MIRE}
SURFACES=(MAIN-set(TREES),ISLET-set(TREES),FAR-set(TREES))


def ix(q):
    return q[0]+W*q[1]


def terrain():
    lo,mid,hi=[[0]*(W*H) for _ in range(3)]
    cap_points=set().union(*CAPS.values())
    all_dry=set().union(*SURFACES)
    cabo.need(len(all_dry)==sum(map(len,SURFACES)) and not all_dry&(MIRE|cap_points)
              and len(TREES)==9*len(TREE_AT) and not set(TREES)&(MIRE|cap_points),
              "shoreline and bank feature overlap")
    for x,y in ALL:
        q=x,y
        i=ix(q)
        ground=art.DIRT if q in PATH|BANK else (385,386,387,388,389)
        lo[i]=MARSH if q in MIRE else ground[(x+3*y+x*y)%len(ground)]
        mid[i]=TREES.get(q,CAP if q in cap_points else 0 if q in all_dry|MIRE else STONE)
    return lo,mid,hi


def graph(g,r,s):
    cabo.need(len(g)==3 and all(len(a)==W*H for a in g),"malformed marsh planes")
    lo,mid,hi=g
    p={int(k):v for k,v in r["passage"].items()}
    z={int(k):v for k,v in r["priority"].items()}
    canopy=set(TREES.values())
    cabo.need(r["palette_id"]==s["palette_slot"]==1 and r["table_sha256"]==cabo.TABLE_HASHES
              and s["palette_name"]=="Outside" and s["pass_table_sha256"]==cabo.TABLE_HASHES["@passages"]
              and s["used_passage_nibbles"][str(MARSH)]==15,"unverified wet palette")
    p[MARSH]=15
    cabo.need(all(v==MARSH or (v in p and p[v]==z[v]==0) for v in lo)
              and all(v in canopy|{0,STONE,CAP} for v in mid)
              and all(p[v]==15 for v in canopy|{STONE,CAP}) and not any(hi),"unaudited Kanto shore tile")

    def open_side(q,mask):
        return 0<=q[0]<W and 0<=q[1]<H and not any(v and p[v]&mask for v in (a[ix(q)] for a in g))

    def dry(q):
        cabo.need(open_side(q,15),"blocked marsh dry landmark")
        seen={q:0}
        todo=deque([q])
        while todo:
            a=todo.popleft()
            for dx,dy,d,e in cabo.DIR:
                b=a[0]+dx,a[1]+dy
                if b not in seen and open_side(a,d) and open_side(b,e):
                    seen[b]=seen[a]+1
                    todo.append(b)
        return seen

    cabo.need(all(mid[ix(k)]==CAP and not open_side(k,15) for k in set().union(*CAPS.values())),"uncovered marsh approach")
    cabo.need({k for k in ALL if lo[ix(k)]==MARSH}==MIRE and all(not open_side(k,15) for k in MIRE),
              "drained marsh or exposed crossing")
    wet_seen={(62,4)}
    wet_queue=[(62,4)]
    for x,y in wet_queue:
        for b in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if b in MIRE and b not in wet_seen:
                wet_seen.add(b)
                wet_queue.append(b)
    cabo.need(wet_seen==MIRE,"marsh no longer one wet channel")
    cabo.need(all(mid[ix(k)]==v and not open_side(k,15) for k,v in TREES.items()),"marsh canopy changed")
    cabo.need(all(lo[ix(k)] in art.DIRT and open_side(k,15) for k in BANK-set(TREES)),"lost dry marsh margin")
    west=MARKS["west"]
    land=dry(west)
    isle=dry((50,19))
    opposite=dry((60,33))
    cabo.need(tuple(map(set,(land,isle,opposite)))==SURFACES,"lost peninsula or opened marsh shortcut")
    cabo.need(all(not any(open_side(k,b) for b in (1,2,4,8)) for k in ALL-set().union(*SURFACES)),
              "opened unaudited shore")
    cabo.need(all(k in land and dry(k)[west]==land[k] for k in MARKS.values()),"missing reversible margin landmark")
    return len(land),len(isle),len(opposite),land[MARKS["north"]],land[MARKS["upper_tip"]],land[MARKS["lower_tip"]]


def reservation():
    reg=cabo.json_read(cabo.HERE/"extended_registry.json")
    cat=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
    owners=cabo.validate(reg)
    cabo.need(cat["owner"]=="paldea","wrong regional candidate")
    for slug,n,code,name in ROSTER:
        key="paldea:sv:"+slug
        slot=reg["maps"].get(key,{})
        expected={"id":n,"key":key,"name":name,"source_code":code,"state":"reference_only"}
        cabo.need(owners.get(n)==key and (slot.get("owner"),slot.get("state"),slot.get("evidence"))
                  ==("paldea","reserved",cabo.PLAN)
                  and [x for x in cat["maps"] if x["id"]==n or x["key"]==key]==[expected],
                  "changed South Five or adjacent reservation")


def proof():
    reservation()
    old=four.proof()
    cabo.need(old["geometry_sha256"]==FOUR_SHA and old["transfers"]==0,"South Four geometry changed")
    g=terrain()
    land,isle,far,north,up,down=graph(g,*palette.receipt())
    blob=cabo.pack({"width":W,"height":H},1,g)
    native=cabo.loads(blob).attrs
    cabo.need((native["@width"],native["@height"],native["@tileset_id"])==(W,H,1)
              and not any(native[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(native["@data"],3,W,H,3)==tuple(v for l in g for v in l),
              "changed swamp after round-trip")
    return {"south_five_reference_only":8016,"unlinked_neighbor_references":[8012,8014],"size":[W,H],
            "connected_mainland_cells":land,"isolated_islet_cells":isle,"isolated_far_bank_cells":far,
            "wet_cells":len(MIRE),"continuous_wet_channels":1,"walkable_muddy_margin_cells":len(BANK-set(TREES)),
            "west_to_north_steps":north,"west_to_upper_tip_steps":up,"west_to_lower_tip_steps":down,
            "landmarks":len(MARKS),"closed_caps":len(CAPS),"tree_stamps":len(TREE_AT),
            "south_four_geometry_sha_unchanged":FOUR_SHA,"geometry_sha256":cabo.sha(blob),
            "allocations":0,"transfers":0,"actors":0,"events":0,"files_written":0,"installed":False}


class Mire(unittest.TestCase):
    def mutate(self,layer,k,v,error):
        a=terrain()
        a[layer][ix(k)]=v
        with self.assertRaisesRegex(ValueError,error):
            graph(a,*palette.receipt())

    def test_separate_authored_marsh(self):
        a=proof()
        self.assertEqual(a,proof())
        self.assertGreater(a["connected_mainland_cells"],500)
        self.assertGreater(a["isolated_islet_cells"],70)
        self.assertEqual(a["transfers"],0)

    def test_neither_neighbor_is_unlocked(self):
        self.mutate(1,(0,32),0,"uncovered marsh approach")
        self.mutate(1,(20,0),0,"uncovered marsh approach")

    def test_no_unproven_ford(self):
        self.mutate(0,(52,12),385,"drained marsh")

    def test_bank_texture_not_road_replacement(self):
        q=next(iter(sorted(BANK-set(TREES))))
        self.mutate(0,q,652,"lost dry marsh margin")

    def test_no_canopy_shortcut(self):
        self.mutate(1,(15,26),0,"marsh canopy changed")

    def test_no_island_takeoff_from_unaudited_corner(self):
        self.mutate(1,(66,40),0,"opened unaudited shore")

    def test_no_palette_switch(self):
        self.mutate(0,MARKS["west"],4400,"unaudited Kanto")


if __name__=="__main__":
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Mire))
    if not r.wasSuccessful() or r.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A13H_SOUTH_FIVE_WETLAND_OK "+json.dumps(proof(),sort_keys=True))
