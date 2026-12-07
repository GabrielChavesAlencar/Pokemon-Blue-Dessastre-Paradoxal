"""A13w: detached Station 3 open meadow and modular shell before a closed door."""
from collections import deque
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13v_station_three_waterfall as prior

cabo,art,BOX=prior.cabo,prior.art,prior.BOX
GRASS=prior.GRASS
STONE,CAP=art.STONE,art.CAP
W,H=66,47
PREV_SHA="759184dfaa2b9435cb22dbc25db230b5983c9448dd7ec9d0394d9898aecac654"
ALL=BOX((0,W-1,0,H-1))
CLIFF=BOX((1,15,13,30))|BOX((48,64,12,40))|BOX((21,49,1,7))
BODY=BOX((26,42,8,14))
# This is the modular Kanto interpretation, not a mesh, emblem, or borrowed footprint.
SHELL=(
    (0,0,0,0,1960,1961,1962,1962,1962,1962,1962,1963,1964,0,0,0,0),
    (0,0,0,1960,1969,1970,1970,1970,1970,1970,1970,1970,1971,1964,0,0,0),
    (0,1960,1969,1970,1970,1970,1970,1970,1970,1970,1970,1970,1970,1970,1971,1964,0),
    (1968,1969,1970,1970,1976,1977,1978,1978,1978,1978,1978,1979,1980,1970,1970,1972,1964),
    (1968,1970,1970,1970,1984,1985,1986,1986,1986,1986,1986,1987,1988,1970,1970,1970,1972),
    (1968,1970,1369,1370,1984,1985,1986,1986,1986,1986,1986,1987,1988,1369,1370,1970,1972),
    (1992,1994,1994,1994,1995,1994,1994,1430,1430,1430,1994,1994,1995,1994,1994,1994,1996),
)
FAC={(26+x,8+y):tile for y,row in enumerate(SHELL) for x,tile in enumerate(row) if tile}
SHUTTER={(x,14) for x in (33,34,35)}
CAPS={"meadow_arrival":{(x,H-1) for x in (16,17,18)},"closed_door":SHUTTER}
SEALED=set().union(*CAPS.values())
ARRIVAL=BOX((16,18,39,45))|BOX((16,27,35,42))
MEADOW=prior.trail.OVAL(31,30,17,12)|BOX((20,37,27,38))|BOX((24,45,19,29))
FORECOURT=prior.trail.OVAL(35,20,14,8)|BOX((30,38,15,20))
PAD=BOX((32,36,15,18))
BOULDERS=BOX((43,45,24,25))|BOX((45,46,26,29))|BOX((20,22,28,29))
TREE_AT=((18,21),(22,31),(39,29),(45,18))
TREES={(x+i,y+j):t for x,y in TREE_AT for j,row in enumerate(art.STAMPS["tree"]) for i,t in enumerate(row)}
OPEN=(ARRIVAL|MEADOW|FORECOURT)-BODY-CLIFF-BOULDERS-TREES.keys()
MARKS={"lower_cap_face":(17,45),"wide_entry":(23,39),"meadow_first":(27,34),"meadow_middle":(32,29),
       "meadow_upper":(36,24),"west_grass":(28,20),"east_boulder_look":(43,22),
       "closed_station_door":(34,15)}
EXPECTED=(0,12,21,31,40,36,49,47)


def at(q):
    return q[0]+q[1]*W


def geometry():
    g=[[0]*(W*H) for _ in range(3)]
    cabo.need(FAC.keys()<=BODY and SHUTTER<=FAC.keys() and all(FAC[q]==1430 for q in SHUTTER)
              and PAD<=OPEN and not TREES.keys()&(FAC.keys()|CLIFF) and not OPEN&SEALED,
              "invalid meadow footprint")
    for x,y in ALL:
        q=x,y
        i=at(q)
        floor=art.STREET if q in PAD else art.DIRT if q in ARRIVAL else GRASS
        g[0][i]=floor[(x+4*y+x*y)%len(floor)]
        g[1][i]=CAP if q in SEALED else 0 if q in OPEN else STONE
        g[2][i]=FAC.get(q,TREES.get(q,0))
    return g


def walk(g,p,start,omit=frozenset()):
    def allowed(q,d):
        return q in ALL and q not in omit and not any(l[at(q)] and p[l[at(q)]]&d for l in g)
    if not allowed(start,15):
        return {}
    d={start:0}
    queue=deque((start,))
    while queue:
        a=queue.popleft()
        for dx,dy,outgoing,incoming in cabo.DIR:
            b=a[0]+dx,a[1]+dy
            if b not in d and allowed(a,outgoing) and allowed(b,incoming):
                d[b]=d[a]+1
                queue.append(b)
    return d


def verify(g,r):
    cabo.need(len(g)==3 and all(len(l)==W*H for l in g),"bad shape or plane size")
    low,mid,top=g
    p={int(k):v for k,v in r["passage"].items()}
    z={int(k):v for k,v in r["priority"].items()}
    scenery=FAC|TREES
    cabo.need(r["palette_id"]==1 and r["table_sha256"]==cabo.TABLE_HASHES and
              all(t in GRASS+art.DIRT+art.STREET and p.get(t)==z.get(t)==0 for t in low)
              and all(t in (0,STONE,CAP) for t in mid) and p.get(STONE)==p.get(CAP)==15
              and all(t==0 or (t in set(scenery.values()) and t in p and t in z) for t in top),
              "unverified Kanto Outside scenery")
    cabo.need({q for q in ALL if mid[at(q)]==CAP}==SEALED,"opened a closed door or arrival cap")
    cabo.need({q for q in ALL if top[at(q)]}==set(scenery) and
              all(top[at(q)]==v and mid[at(q)]==(CAP if q in SHUTTER else STONE) for q,v in scenery.items()),
              "facade or trees could be walked through")
    cabo.need(all(mid[at(q)]==STONE for q in CLIFF|BOULDERS),"opening through cliffs or boulders")
    cabo.need({q for q in ALL if low[at(q)] in art.STREET}==PAD,"dry threshold paving moved")
    start,end=MARKS["lower_cap_face"],MARKS["closed_station_door"]
    got=walk(g,p,start)
    by_cells={q for q in ALL if all(not l[at(q)] or p[l[at(q)]]==0 for l in g)}
    cabo.need(set(got)==by_cells==OPEN and not any(q[0] in (0,W-1) or q[1] in (0,H-1) for q in got),
              "unapproved side exit or closed path")
    cabo.need(tuple(got[q] for q in MARKS.values())==EXPECTED and
              all(walk(g,p,q).get(start)==got[q] for q in MARKS.values()),"unexpected stepping distances")
    cabo.need(end not in walk(g,p,start,BOX((16,18,44,44))),"arrival bypasses the lower trail")
    return got


def preserve(old):
    cabo.need(old["geometry_sha256"]==PREV_SHA and old["sealed_caps"]==2 and
              not any(old[k] for k in ("installed","linked_seam","station_3_built","secret_cave_created","transfers")),
              "prior waterfall QA map changed or opened")


def pack_and_prove():
    _, old=prior.pack_and_prove()
    preserve(old)
    g=geometry()
    blob=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(blob).attrs
    v=cabo.table(m["@data"],3,W,H,3)
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and v==tuple(t for l in g for t in l),"unexpected install data in exterior map")
    d=verify([v[i*W*H:(i+1)*W*H] for i in range(3)],prior.trail.landing.gate.receipt())
    sha=cabo.sha(blob)
    cabo.need(sha not in (prior.UPSTREAM_SHA,prior.station.prior.STATION_1_EXT_SHA),
              "incorrectly reused a previous station's geometry")
    return blob,{"size":[W,H],"dry_cells":len(d),"geometry_sha256":sha,"upstream_waterfall_sha256":PREV_SHA,
                 "sealed_caps":len(CAPS),"reference_only":8054,"facade_tiles":len(FAC),
                 "grass_meadow_tiles":len(MEADOW&OPEN-PAD-ARRIVAL),"boulder_tiles":len(BOULDERS),
                 "threshold_tiles":len(PAD),"steps_from_meadow_entry":{k:d[q] for k,q in MARKS.items()},
                 "paired_seam":False,"cave_or_tunnel":False,"interior":False,"door_open":False,
                 "events":0,"actors":0,"lock_changes":0,"encounters":0,"allocations":0,"transfers":0,
                 "installed":False}


def diagram():
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="830" height="630">',
       '<rect width="830" height="630" fill="#223238"/>',
       '<text x="16" y="24" fill="#fff" font-size="16" font-family="sans-serif">PALDEA | Research Station 3 meadow exterior</text>']
    for x,y in sorted(ALL,key=lambda q:(q[1],q[0])):
        q=x,y
        c=("#d49255" if q in SEALED else "#dae4e4" if q in FAC else "#414d56" if q in CLIFF
           else "#315745" if q in TREES else "#617078" if q in BOULDERS else "#eadb9c" if q in PAD
           else "#b4a37a" if q in ARRIVAL and q in OPEN else "#88a96e" if q in OPEN else "#4c5963")
        s.append(f'<rect x="{16+12*x}" y="{40+12*y}" width="12" height="12" fill="{c}"/>')
    for name,(x,y) in MARKS.items():
        s.append(f'<circle cx="{22+12*x}" cy="{46+12*y}" r="4" fill="white"><title>{name}</title></circle>')
    s.extend(['<text x="16" y="617" fill="#f0f2df" font-size="13" font-family="sans-serif">'
              'Green: open meadow | Orange: sealed | White: station facade | No route to caves</text>','</svg>'])
    return "\n".join(s)+"\n"


class Exterior(unittest.TestCase):
    def mutate(self,l,q,v,msg):
        g=geometry()
        g[l][at(q)]=v
        with self.assertRaisesRegex(ValueError,msg):
            verify(g,prior.trail.landing.gate.receipt())

    def test_map_round_trip_wide_meadow(self):
        a=pack_and_prove()
        self.assertEqual(a,pack_and_prove())
        self.assertEqual((a[1]["dry_cells"],a[1]["steps_from_meadow_entry"]["closed_station_door"]),(754,47))

    def test_two_caps(self):
        self.mutate(1,(34,14),0,"opened a closed door")
        self.mutate(1,(17,46),0,"opened a closed door")

    def test_no_cave_tunnel_even_if_out_of_main_path(self):
        self.mutate(1,(50,23),0,"cliffs or boulders")
        self.mutate(1,(4,38),0,"unapproved side exit")

    def test_solid_facade_and_landmarks(self):
        self.mutate(1,(34,12),0,"facade or trees")
        self.mutate(2,(22,31),0,"facade or trees")
        self.mutate(1,(45,26),0,"cliffs or boulders")

    def test_no_water_or_wrong_paving(self):
        self.mutate(0,(35,16),96,"unverified Kanto")
        self.mutate(0,(35,16),GRASS[0],"threshold paving")

    def test_preserve_waterfall_and_no_link(self):
        _, old=prior.pack_and_prove()
        preserve(old)
        with self.assertRaisesRegex(ValueError,"prior waterfall"):
            preserve(old|{"linked_seam":True})

    def test_symbolic_diagram(self):
        s=diagram()
        self.assertNotIn("<image",s)
        self.assertIn("No route to caves",s)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,help="new directory for detached artifacts")
    a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Exterior))
    if not r.wasSuccessful() or r.testsRun!=7:
        raise SystemExit(1)
    blob,stats=pack_and_prove()
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/"Research-Station-3-Exterior-QA.rxdata").write_bytes(blob)
        (a.out/"Research-Station-3-Exterior-Collision.svg").write_text(diagram(),encoding="utf-8")
        (a.out/"receipt.json").write_text(json.dumps(stats,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13W_STATION_3_MEADOW_EXTERIOR_OK "+json.dumps(stats,sort_keys=True))
