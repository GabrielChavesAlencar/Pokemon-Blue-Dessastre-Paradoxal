"""A13k dry foothold along West One's turbine ridge; no tower or Titan interaction."""
from collections import deque
import json
import unittest

import paldea_artazon as art
import paldea_a08a_medali_eatery_exterior as model
import paldea_a13b_east_three_quarry as shapes
import paldea_a13j_asado_dune_basin as asado

cabo=art.cabo
BOX=model.box
OVAL=shapes.ellipse
W,H=70,45
STONE,CAP=art.STONE,art.CAP
ASADO_SHA="db96ddb844de675803d753c606ed97b71ce88b35b70c92758b4ea029c5c44c2b"
MAPS=(("province_07",8018,"P07","West Province (Area One)"),
      ("cortondo",8003,"C04","Cortondo"),("asado_desert",8034,"named_area","Asado Desert"))
CAPS={"south":{(x,44) for x in (7,8,9)},"ridge":{(x,0) for x in (56,57,58)}}
M={"south":(8,43),"ridge":(57,1),"first_plinth":(18,34),"second_plinth":(36,23),
   "third_plinth":(56,13),"first_turn":(25,29),"second_turn":(44,19),"outer_look":(30,39)}
ROAD=(BOX((7,10,37,43))|BOX((9,19,35,39))|BOX((17,25,32,36))|BOX((23,27,27,34))|
      BOX((25,36,24,28))|BOX((34,44,21,25))|BOX((41,46,17,24))|BOX((44,56,15,20))|
      BOX((54,59,10,17))|BOX((55,59,1,13))|BOX((22,30,34,39)))
TERRACES=(BOX((13,22,26,36)),BOX((31,41,13,25)),BOX((50,62,3,16)))
# Static silhouette composition using only existing Kanto palette tiles.
# Never reused from original Paldea game artwork and never climbable.
FOOTINGS=((15,27),(33,15),(53,5))
BLADES=(
    (0,0,1853,0,0),
    (0,0,1853,1853,1853),
    (1853,1853,1853,0,0),
    (0,0,1962,0,0),
    (0,0,1970,0,0),
    (0,0,1978,0,0),
    (0,1992,1995,1996,0),
)
DECOR={ (x+a,y+b):t for x,y in FOOTINGS for b,row in enumerate(BLADES) for a,t in enumerate(row) if t }
BASES={q for x,y in FOOTINGS for q in BOX((x+1,x+3,y+6,y+6))}
# Soil around each bend is open; a narrow turf shoulder is allowed to return
# from the outer viewpoint, not to fall to a lower route.
HOLLOW=OVAL(39,36,5,3)
SHELF=(ROAD|set().union(*TERRACES))-set(DECOR)
ALL=BOX((0,W-1,0,H-1))
CUT_W=BOX((7,10,41,41))
CUT_N=BOX((55,59,2,2))


def at(q):
    return q[0]+W*q[1]


def geometry():
    lo,mid,hi=[[0]*(W*H) for _ in range(3)]
    ends=set().union(*CAPS.values())
    cabo.need(set(DECOR)<=set().union(*TERRACES) and not SHELF&(HOLLOW|ends)
              and not set(DECOR)&(HOLLOW|ends) and BASES<=set(DECOR)
              and all(q in SHELF for q in M.values()),"misplaced authored wind-ridge tile")
    for x,y in ALL:
        q=x,y
        p=at(q)
        kit=art.STREET if q in set().union(*TERRACES) and q not in ROAD else art.DIRT if q in ROAD else (385,386,387,388,389)
        lo[p]=kit[(x+2*y+x*y)%len(kit)]
        mid[p]=CAP if q in ends else 0 if q in SHELF|HOLLOW else STONE
        hi[p]=DECOR.get(q,0)
    return lo,mid,hi


def audit(g,r):
    cabo.need(len(g)==3 and all(len(p)==W*H for p in g),"malformed dry ridge")
    lo,mid,hi=g
    p={int(k):v for k,v in r["passage"].items()}
    z={int(k):v for k,v in r["priority"].items()}
    cabo.need(r["palette_id"]==1 and r["table_sha256"]==cabo.TABLE_HASHES and all(v in p and p[v]==z[v]==0 for v in lo)
              and all(v in (0,STONE,CAP) for v in mid) and (p[STONE],p[CAP])==(15,15)
              and all(v==0 or v in set(DECOR.values()) for v in hi)
              and (p[1853],z[1853])==(0,1),"unaudited Kanto wind-ridge tile")

    def can(q,m):
        return 0<=q[0]<W and 0<=q[1]<H and not any(t and p[t]&m for t in (a[at(q)] for a in g))

    def traverse(start,omit=frozenset()):
        cabo.need(can(start,15) and start not in omit,"blocked authored ridge marker")
        seen={start:0}
        queue=deque([start])
        while queue:
            a=queue.popleft()
            for dx,dy,d,e in cabo.DIR:
                b=a[0]+dx,a[1]+dy
                if b not in seen and b not in omit and can(a,d) and can(b,e):
                    seen[b]=seen[a]+1
                    queue.append(b)
        return seen

    cabo.need(all(mid[at(q)]==CAP and not can(q,15) for q in set().union(*CAPS.values())),"opened ridge approach")
    cabo.need({q for q in ALL if hi[at(q)]}==set(DECOR)
              and all(hi[at(q)]==v and mid[at(q)]==STONE and not can(q,15) for q,v in DECOR.items()),
              "changed turbine silhouette or opened climb")
    path=traverse(M["south"])
    hollow=traverse((39,36))
    cabo.need(set(path)==SHELF and set(hollow)==HOLLOW,"opened unsupported drop or broke upper road")
    cabo.need(all(not any(can(q,k) for k in (1,2,4,8)) for q in ALL-SHELF-HOLLOW),"unreviewed ridge edge")
    cabo.need(all(q in path and traverse(q)[M["south"]]==path[q] for q in M.values()),
              "lost dry turn or return path")
    cabo.need(M["ridge"] not in traverse(M["south"],CUT_W) and M["south"] not in traverse(M["ridge"],CUT_N),
              "unproved alternate outside ridge")
    return len(path),len(hollow),path[M["ridge"]],[path[M[k]] for k in ("first_plinth","second_plinth","third_plinth")]


def held():
    reg=cabo.json_read(cabo.HERE/"extended_registry.json")
    cat=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
    ids=cabo.validate(reg)
    cabo.need(cat["owner"]=="paldea","incorrect profile owner")
    for slug,n,code,name in MAPS:
        key="paldea:sv:"+slug
        row=reg["maps"].get(key,{})
        expected={"id":n,"key":key,"name":name,"source_code":code,"state":"reference_only"}
        cabo.need(ids.get(n)==key and (row.get("owner"),row.get("state"),row.get("evidence"))
                  ==("paldea","reserved",cabo.PLAN)
                  and [r for r in cat["maps"] if r["id"]==n or r["key"]==key]==[expected],
                  "unexpected West One or neighboring allocation")


def receipt():
    return cabo.json_read(model.PALETTE)


def proof():
    held()
    old=asado.proof()
    cabo.need(old["geometry_sha256"]==ASADO_SHA and old["events"]==old["transfers"]==0,"Asado baseline changed")
    g=geometry()
    road,low,total,t=audit(g,receipt())
    blob=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(blob).attrs
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(m["@data"],3,W,H,3)==tuple(v for l in g for v in l),"round-trip altered ridge")
    return {"west_one_reference_only":8018,"other_unlinked_references":[8003,8034],"size":[W,H],
            "reachable_dry_cells":road,"isolated_lower_hollow_cells":low,"south_to_ridge_steps":total,
            "steps_to_plinths":t,"stationary_turbine_silhouettes":len(FOOTINGS),"blocked_plinth_base_cells":len(BASES),
            "landmarks":len(M),"sealed_caps":len(CAPS),"geometry_sha256":cabo.sha(blob),"asado_sha_unchanged":ASADO_SHA,
            "actors":0,"events":0,"allocations":0,"transfers":0,"files_written":0,"installed":False,
            "titan_or_climb_runtime":False}


class WindFarm(unittest.TestCase):
    def break_tile(self,l,q,t,rule):
        g=geometry()
        g[l][at(q)]=t
        with self.assertRaisesRegex(ValueError,rule):
            audit(g,receipt())

    def test_distinct_west_one_walk(self):
        p=proof()
        self.assertEqual(p,proof())
        self.assertGreater(p["reachable_dry_cells"],550)
        self.assertEqual(p["stationary_turbine_silhouettes"],3)
        self.assertEqual(p["sealed_caps"],2)

    def test_no_bypass_through_turbine(self):
        self.break_tile(1,(17,33),0,"opened climb")

    def test_no_expected_blade_deleted(self):
        self.break_tile(2,(35,15),0,"changed turbine silhouette")

    def test_no_escape_north_or_south(self):
        self.break_tile(1,(57,0),0,"opened ridge approach")
        self.break_tile(1,(8,44),0,"opened ridge approach")

    def test_no_unverified_slope_onto_hollow(self):
        self.break_tile(1,(39,32),0,"unsupported drop")

    def test_no_unverified_outer_edge(self):
        self.break_tile(1,(0,0),0,"unreviewed ridge edge")

    def test_only_known_palette(self):
        self.break_tile(0,M["south"],96,"unaudited Kanto")


if __name__=="__main__":
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(WindFarm))
    if not r.wasSuccessful() or r.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A13K_WEST_ONE_TURBINE_RIDGE_OK "+json.dumps(proof(),sort_keys=True))
