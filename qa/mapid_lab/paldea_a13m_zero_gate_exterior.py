"""A13m dry Zero Gate exterior and closed gate façade, no Area Zero usable entry."""
from collections import deque
import json
import unittest

import paldea_artazon as art
import paldea_a08a_medali_eatery_exterior as model
import paldea_a13b_east_three_quarry as geom
import paldea_a13k_west_one_turbine_ridge as ridge

cabo=art.cabo
BOX=model.box
W,H=64,43
STONE,CAP=art.STONE,art.CAP
RIDGE_SHA="dd88e98e016d7341a1581d09bfd771a8ea57b5ea7bda0e9785ff0d95ed6fc466"
REG=(("zero_gate",8050,"named_area","Zero Gate"),
     ("area_zero_descent",8051,"named_area","Descida da Área Zero"),
     ("province_09",8020,"P09","West Province (Area Three)"),("medali",8009,"C10","Medali"))
CAPS={"outside_hill":{(0,y) for y in (35,36,37)},
      "shutter":{(x,12) for x in range(42,47)}}
MARKS={"hill_entry":(1,36),"lower_bend":(13,34),"upper_bend":(19,23),"rim_view":(27,15),
       "outer_court":(35,23),"ramp_end":(44,13),"west_lamp_view":(39,17),"east_lamp_view":(49,17)}
CORNERS=(BOX((1,16,34,38))|BOX((10,15,29,37))|BOX((13,22,28,31))|
         BOX((18,22,21,29))|BOX((18,29,19,24))|BOX((26,34,16,20))|BOX((24,29,14,18)))
FORECOURT=BOX((30,55,15,25))|geom.ellipse(41,19,11,7)
RAMP=BOX((40,48,13,16))
# Flared, inert silhouette composed from existing Kanto tiles; not replicated
# artwork, a transition door, cue, or editable opening.
BODY=(
    (0,0,0,1960,1961,1962,1962,1962,1962,1963,1964,0,0,0,0),
    (0,0,1960,1969,1970,1970,1970,1970,1970,1970,1971,1964,0,0,0),
    (0,1960,1969,1970,1968,1369,1430,1430,1430,1370,1972,1971,1964,0,0),
    (1960,1969,1970,1970,1976,1977,1978,1978,1978,1979,1980,1970,1971,1964,0),
    (1968,1970,1970,1970,1984,1985,1986,1986,1986,1987,1988,1970,1970,1972,1964),
    (1992,1994,1994,1994,1995,1430,1430,1430,1430,1430,1995,1994,1994,1996,1996),
)
# The shutter is at x42..46 on façade row 5 (local columns 5..9).
FACADE={(37+x,7+y):t for y,row in enumerate(BODY) for x,t in enumerate(row) if t}
LAMPS={ (39,15):1853, (39,16):1369, (49,15):1853, (49,16):1370 }
DETAIL=FACADE|LAMPS
FOOT=(CORNERS|FORECOURT|RAMP)-set(DETAIL)
RIM=(BOX((23,35,11,13))|BOX((31,37,14,15))|BOX((53,60,6,13)))-set(DETAIL)-FOOT
CUT=BOX((18,22,26,26))
ALL=BOX((0,W-1,0,H-1))


def i(q):
    return q[0]+W*q[1]


def geometry():
    lo,mid,hi=[[0]*(W*H) for _ in range(3)]
    stops=set().union(*CAPS.values())
    cabo.need(CAPS["shutter"]<=set(FACADE) and not FOOT&(RIM|stops)
              and not set(LAMPS)&set(FACADE) and all(q in FOOT for q in MARKS.values()),
              "invalid gate or threshold position")
    for x,y in ALL:
        q=x,y
        at=i(q)
        flooring=art.STREET if q in FORECOURT|RAMP else art.DIRT if q in CORNERS else (385,386,387,388,389)
        lo[at]=flooring[(x+5*y+x*y)%len(flooring)]
        mid[at]=CAP if q in stops else 0 if q in FOOT else STONE
        hi[at]=DETAIL.get(q,0)
    return lo,mid,hi


def verify(g,r):
    cabo.need(len(g)==3 and all(len(p)==W*H for p in g),"malformed gate exterior")
    lo,mid,hi=g
    p={int(k):v for k,v in r["passage"].items()}
    z={int(k):v for k,v in r["priority"].items()}
    cabo.need(r["palette_id"]==1 and r["table_sha256"]==cabo.TABLE_HASHES
              and all(t in p and p[t]==z[t]==0 for t in lo)
              and all(t in (0,STONE,CAP) for t in mid) and (p[STONE],p[CAP])==(15,15)
              and all(t==0 or t in set(DETAIL.values()) for t in hi),"unaudited Kanto facility tile")

    def dry(q,bit):
        return 0<=q[0]<W and 0<=q[1]<H and not any(t and p[t]&bit for t in (plane[i(q)] for plane in g))

    def walk(q,omit=frozenset()):
        cabo.need(dry(q,15) and q not in omit,"blocked dry Zero Gate landmark")
        seen={q:0}
        queue=deque([q])
        while queue:
            a=queue.popleft()
            for dx,dy,d,e in cabo.DIR:
                b=a[0]+dx,a[1]+dy
                if b not in seen and b not in omit and dry(a,d) and dry(b,e):
                    seen[b]=seen[a]+1
                    queue.append(b)
        return seen

    cabo.need(all(mid[i(q)]==CAP and not dry(q,15) for q in set().union(*CAPS.values())),
              "unsealed gate or hill approach")
    cabo.need(all(mid[i(q)]==STONE and not dry(q,15) for q in RIM),"opened crater rim")
    cabo.need({q for q in ALL if hi[i(q)]}==set(DETAIL)
              and all(hi[i(q)]==v and not dry(q,15) and mid[i(q)] in (STONE,CAP) for q,v in DETAIL.items()),
              "facility façade or lamps changed/opened")
    cabo.need(all(not any(dry(q,k) for k in (1,2,4,8)) for q in ALL-FOOT),"opened unreviewed ledge")
    start=MARKS["hill_entry"]
    path=walk(start)
    cabo.need(set(path)==FOOT and all(v in path and walk(v)[start]==path[v] for v in MARKS.values()),
              "lost one-way relief or disconnected dry ramp")
    cabo.need(MARKS["ramp_end"] not in walk(start,CUT) and all(path[q] for q in MARKS.values() if q!=start),
              "unproven uphill bypass")
    return len(path),path[MARKS["rim_view"]],path[MARKS["outer_court"]],path[MARKS["ramp_end"]]


def ownership():
    registry=cabo.json_read(cabo.HERE/"extended_registry.json")
    catalog=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
    ids=cabo.validate(registry)
    cabo.need(catalog["owner"]=="paldea","wrong source territory")
    for slug,id_,code,name in REG:
        key="paldea:sv:"+slug
        row=registry["maps"].get(key,{})
        expected={"id":id_,"key":key,"name":name,"source_code":code,"state":"reference_only"}
        cabo.need(ids.get(id_)==key and (row.get("owner"),row.get("state"),row.get("evidence"))
                  ==("paldea","reserved",cabo.PLAN)
                  and [q for q in catalog["maps"] if q["id"]==id_ or q["key"]==key]==[expected],
                  "changed Zero Gate or neighboring reserve")


def receipt():
    return cabo.json_read(model.PALETTE)


def proof():
    ownership()
    prior=ridge.proof()
    cabo.need(prior["geometry_sha256"]==RIDGE_SHA and prior["transfers"]==0,"West One baseline changed")
    g=geometry()
    cells,look,court,ramp=verify(g,receipt())
    blob=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(blob).attrs
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and cabo.table(m["@data"],3,W,H,3)==tuple(v for l in g for v in l),"round-trip changed external shell")
    return {"zero_gate_reference_only":8050,"unlinked_references":[8051,8020,8009],"size":[W,H],
            "reachable_dry_cells":cells,"steps_to_rim_view":look,"steps_to_outer_court":court,
            "steps_to_closed_ramp":ramp,"inert_facade_cells":len(FACADE),"blocked_crater_rim_cells":len(RIM),
            "sealed_caps":len(CAPS),"landmarks":len(MARKS),"allocations":0,"transfers":0,"events":0,"actors":0,
            "geometry_sha256":cabo.sha(blob),"west_one_sha_unchanged":RIDGE_SHA,"installed":False,
            "files_written":0,"story_or_descent_enabled":False}


class ZeroExterior(unittest.TestCase):
    def mutate(self,l,q,v,msg):
        g=geometry()
        g[l][i(q)]=v
        with self.assertRaisesRegex(ValueError,msg):
            verify(g,receipt())

    def test_distinct_dry_approach(self):
        a=proof()
        self.assertEqual(a,proof())
        self.assertGreater(a["reachable_dry_cells"],425)
        self.assertFalse(a["story_or_descent_enabled"])

    def test_no_future_gate_seam(self):
        self.mutate(1,(0,36),0,"unsealed gate")
        self.mutate(1,(44,12),0,"unsealed gate")

    def test_no_crater_drop(self):
        self.mutate(1,(34,12),0,"opened crater rim")

    def test_no_unverified_lamp(self):
        self.mutate(2,(49,15),0,"facility façade")

    def test_no_outer_door_from_side(self):
        self.mutate(1,(63,42),0,"unreviewed ledge")

    def test_ramp_keeps_dry_return(self):
        self.mutate(1,(44,13),STONE,"lost one-way relief")

    def test_dry_palette_only(self):
        self.mutate(0,(35,23),96,"unaudited Kanto")


if __name__=="__main__":
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ZeroExterior))
    if not r.wasSuccessful() or r.testsRun!=7:
        raise SystemExit(1)
    print("MAPID_PALDEA_A13M_ZERO_GATE_EXTERIOR_OK "+json.dumps(proof(),sort_keys=True))
