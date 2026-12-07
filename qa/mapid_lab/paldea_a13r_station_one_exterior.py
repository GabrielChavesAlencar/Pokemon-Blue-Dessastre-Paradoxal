"""A13r: original detached Research Station 1 exterior, without interior or runtime."""
from collections import deque
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13q_area_zero_west_trail as trail

cabo,art,BOX=trail.cabo,trail.art,trail.BOX
GRASS,WEST_SHA=trail.GRASS,"6ea5e4c2fe9f6f8d7fd396cd7e5665e82a746392756cab7131853a606b29f52f"
STONE,CAP=art.STONE,art.CAP
W,H=61,43
ALL=BOX((0,W-1,0,H-1))
# Original stepped Kanto silhouette. No exterior pixels, decals or assets extracted from S/V.
SHELL=(
    (0,0,0,0,1960,1961,1962,1962,1962,1963,1964,0,0,0,0),
    (0,0,0,1960,1969,1970,1970,1970,1970,1970,1971,1964,0,0,0),
    (0,0,1960,1969,1970,1970,1970,1970,1970,1970,1970,1971,1964,0,0),
    (0,1960,1969,1970,1976,1977,1978,1978,1978,1979,1980,1970,1971,1964,0),
    (1968,1969,1970,1970,1984,1985,1986,1986,1986,1987,1988,1970,1970,1972,1964),
    (1968,1970,1369,1370,1984,1985,1986,1986,1986,1987,1988,1369,1370,1970,1972),
    (1992,1994,1994,1994,1995,1994,1430,1430,1430,1994,1995,1994,1994,1994,1996),
)
FAC={(31+x,12+y):t for y,row in enumerate(SHELL) for x,t in enumerate(row) if t}
SHUTTER={(x,18) for x in (37,38,39)}
CAPS={"north_ramp":{(x,0) for x in (10,11,12)},"closed_shutter":SHUTTER}
BLOCKS=set().union(*CAPS.values())
STANDS=((25,19),(30,28),(44,21),(16,15))
TREES={(x+i,y+j):t for x,y in STANDS for j,row in enumerate(art.STAMPS["tree"]) for i,t in enumerate(row)}
BOULDERS={(22,15),(26,24),(41,26)}
CORNERS=(BOX((10,12,1,12))|BOX((10,22,10,14))|BOX((20,24,12,24))|BOX((20,32,22,26)))
APRON=BOX((31,46,19,30))|trail.OVAL(37,25,11,7)
PAD=BOX((36,40,19,22))
DRY=(CORNERS|APRON)-set(FAC)-set(TREES)-BOULDERS
RIM=BOX((2,18,18,36))-set(TREES)
MARKS={"upper_arrival":(11,1),"ridge_turn":(17,11),"rocky_ramp":(22,19),
       "open_lawn":(27,23),"forecourt":(34,26),"closed_station_door":(38,19),
       "east_grass":(43,23),"west_cliff_view":(29,25)}
EXPECTED=(0,16,29,38,48,51,54,42)


def index(q):
    return q[0]+q[1]*W


def geometry():
    g=[[0]*(W*H) for _ in range(3)]
    cabo.need(SHUTTER<=set(FAC) and not set(FAC)&set(TREES)
              and all(FAC[q]==1430 for q in SHUTTER) and not RIM&DRY,"invalid facade footprint")
    for x,y in ALL:
        q=x,y
        i=index(q)
        floor=art.DIRT if q in CORNERS else art.STREET if q in PAD else GRASS
        g[0][i]=floor[(x+3*y+x*y)%len(floor)]
        g[1][i]=CAP if q in BLOCKS else 0 if q in DRY else STONE
        g[2][i]=FAC.get(q,TREES.get(q,0))
    return g


def flood(g,p,start,omit=frozenset()):
    def allowed(q,d):
        return q in ALL and q not in omit and all(
            not l[index(q)] or p[l[index(q)]]&d==0 for l in g
        )
    if not allowed(start,15):
        return {}
    got={start:0}
    queue=deque((start,))
    while queue:
        a=queue.popleft()
        for dx,dy,d,e in cabo.DIR:
            b=a[0]+dx,a[1]+dy
            if b not in got and allowed(a,d) and allowed(b,e):
                got[b]=got[a]+1
                queue.append(b)
    return got


def verify(g,r):
    cabo.need(len(g)==3 and all(len(l)==W*H for l in g),"malformed station exterior")
    lo,mid,top=g
    p={int(k):v for k,v in r["passage"].items()}
    z={int(k):v for k,v in r["priority"].items()}
    motifs=FAC|TREES
    cabo.need(r["palette_id"]==1 and r["table_sha256"]==cabo.TABLE_HASHES and
              all(t in GRASS+art.DIRT+art.STREET and p.get(t)==z.get(t)==0 for t in lo)
              and all(t in (0,STONE,CAP) for t in mid) and p.get(STONE)==p.get(CAP)==15
              and all(t==0 or (t in set(motifs.values()) and t in p and t in z) for t in top),
              "not audited Kanto Outside facade")
    cabo.need({q for q in ALL if mid[index(q)]==CAP}==BLOCKS,"opened closed north or door")
    cabo.need({q for q in ALL if top[index(q)]}==set(motifs) and
              all(top[index(q)]==t and mid[index(q)]==(CAP if q in SHUTTER else STONE)
                  for q,t in motifs.items()),"shell or canopy lost its explicit blocking mask")
    cabo.need(all(mid[index(q)]==STONE for q in RIM|BOULDERS),"changed cliff or boulder mask")
    cabo.need({q for q in ALL if lo[index(q)] in art.STREET}==PAD and PAD<=DRY,
              "threshold pad is not a dry square")
    start,door=MARKS["upper_arrival"],MARKS["closed_station_door"]
    d=flood(g,p,start)
    direct={q for q in ALL if all(not l[index(q)] or p[l[index(q)]]==0 for l in g)}
    cabo.need(set(d)==direct==DRY and not {q for q in d if q[0] in (0,W-1) or q[1] in (0,H-1)},
              "lost forecourt or opened an unreviewed exit")
    cabo.need(tuple(d[q] for q in MARKS.values())==EXPECTED and
              all(flood(g,p,q).get(start)==d[q] for q in MARKS.values()),"station walking path changed")
    cabo.need(door not in flood(g,p,start,BOX((20,24,17,17))),"cliff skips the ramp")
    return d


def prior_contact(prior):
    cabo.need(prior["geometry_sha256"]==WEST_SHA and prior["both_ends_sealed"]
              and prior["transfers"]==0 and not prior["station_built"]
              and {x for x,y in trail.CAPS["lower_approach_face"] if y==trail.H-1}
                  =={x for x,y in CAPS["north_ramp"] if y==0}=={10,11,12}
              and trail.MARKS["before_station_limit"]==(11,trail.H-2)
              and MARKS["upper_arrival"]==(11,1),"upstream sealed contact moved")


def pack_and_prove():
    _, prev=trail.pack_and_prove()
    prior_contact(prev)
    g=geometry()
    blob=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(blob).attrs
    table=cabo.table(m["@data"],3,W,H,3)
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1) and
              not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and table==tuple(t for l in g for t in l),"wrong map round trip")
    d=verify([table[i*W*H:(i+1)*W*H] for i in range(3)],trail.landing.gate.receipt())
    return blob,{"size":[W,H],"dry_cells":len(d),"geometry_sha256":cabo.sha(blob),
                 "facade_cells":len(FAC),"walkable_threshold_pad":len(PAD),"sealed_caps":len(CAPS),
                 "steps_from_arrival":{k:d[q] for k,q in MARKS.items()},"west_trail_sha256":WEST_SHA,
                 "reference_only":[8051,8052],"closed_alignment_columns":[10,11,12],
                 "door_installed":False,"interior":False,"installed":False,"lock_changes":0,
                 "new_ids":0,"transfers":0,"events":0,"actors":0,"encounters":0}


def schematic():
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="764" height="607">',
       '<rect width="764" height="607" fill="#19262e"/>',
       '<text x="16" y="24" fill="#fff" font-size="17" font-family="sans-serif">PALDEA | Research Station 1 exterior</text>']
    for x,y in sorted(ALL,key=lambda q:(q[1],q[0])):
        q=x,y
        color=("#d78347" if q in BLOCKS else "#d9e4e5" if q in FAC else "#305b4b" if q in TREES else
               "#e0d1a2" if q in PAD else "#b9a16e" if q in CORNERS and q in DRY else
               "#81a461" if q in DRY else "#404c55" if q in RIM else "#53616a")
        s.append(f'<rect x="{16+12*x}" y="{42+12*y}" width="12" height="12" fill="{color}"/>')
    for name,(x,y) in MARKS.items():
        s.append(f'<circle cx="{22+12*x}" cy="{48+12*y}" r="4" fill="#f6f5e9"><title>{name}</title></circle>')
    s.extend(['<text x="16" y="585" fill="#e8eddc" font-size="14" font-family="sans-serif">'
              'White: inaccessible shell | Orange: sealed | Grey: rock | No interior or event</text>','</svg>'])
    return "\n".join(s)+"\n"


class Exterior(unittest.TestCase):
    def mutate(self,z,q,t,phrase):
        g=geometry()
        g[z][index(q)]=t
        with self.assertRaisesRegex(ValueError,phrase):
            verify(g,trail.landing.gate.receipt())

    def test_rxdata_and_bidirectional_path(self):
        a=pack_and_prove()
        self.assertEqual(a,pack_and_prove())
        self.assertEqual((a[1]["dry_cells"],a[1]["steps_from_arrival"]["closed_station_door"]),(392,51))

    def test_caps_stay_closed(self):
        self.mutate(1,(11,0),0,"opened closed")
        self.mutate(1,(38,18),0,"opened closed")

    def test_facade_not_only_decoration(self):
        self.mutate(1,(37,16),0,"blocking mask")
        self.mutate(2,(37,16),0,"blocking mask")
        self.mutate(2,(38,18),1370,"blocking mask")

    def test_no_cliff_edge_shortcuts(self):
        self.mutate(1,(14,27),0,"changed cliff")
        self.mutate(1,(60,24),0,"unreviewed exit")

    def test_threshold_only_at_south_face(self):
        self.mutate(0,(38,19),GRASS[0],"threshold pad")
        self.mutate(0,(54,24),art.STREET[0],"threshold pad")

    def test_only_old_sealed_lane_matches(self):
        _, prev=trail.pack_and_prove()
        prior_contact(prev)
        for fake in ({"geometry_sha256":"forged"},{"transfers":1},{"station_built":True}):
            with self.assertRaisesRegex(ValueError,"upstream sealed"):
                prior_contact(prev|fake)

    def test_symbolic_svg_no_assets(self):
        s=schematic()
        self.assertNotIn("<image",s)
        self.assertIn("No interior or event",s)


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
        (a.out/"Research-Station-1-Exterior-QA.rxdata").write_bytes(blob)
        (a.out/"Research-Station-1-Exterior-Collision.svg").write_text(schematic(),encoding="utf-8")
        (a.out/"receipt.json").write_text(json.dumps(stats,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13R_STATION_1_EXTERIOR_OK "+json.dumps(stats,sort_keys=True))
