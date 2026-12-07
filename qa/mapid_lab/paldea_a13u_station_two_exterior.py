"""A13u: original dry Station 2 cliff-side exterior, still detached."""
from collections import deque
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13t_station_two_cliffwalk as prior

cabo,art,BOX=prior.cabo,prior.art,prior.BOX
GRASS=prior.GRASS
STONE,CAP=art.STONE,art.CAP
W,H=58,43
PREV_SHA="3e1795778c6f02a3561f7ba87b0d5a775032f97ef728223e0c3e137761016798"
ALL=BOX((0,W-1,0,H-1))
CLIFF=BOX((51,57,7,34))|BOX((31,56,1,13))|BOX((49,56,17,30))
BODY=BOX((34,52,14,21))
# Same modular family, original asymmetrical cliff-side silhouette, no copied graphic.
STAMP=(
    (0,0,0,1960,1961,1962,1962,1962,1962,1962,1962,1962,1962,1962,1963,1964,0,0,0),
    (0,0,1960,1969,1970,1970,1970,1970,1970,1970,1970,1970,1970,1970,1970,1971,1964,0,0),
    (0,1960,1969,1970,1970,1970,1970,1970,1970,1970,1970,1970,1970,1970,1970,1970,1971,1964,0),
    (1968,1969,1970,1970,1976,1977,1978,1978,1979,1980,1970,1970,1976,1977,1980,1970,1972,1964,0),
    (1968,1970,1970,1970,1984,1985,1986,1986,1987,1988,1970,1970,1984,1985,1988,1970,1970,1972,1964),
    (1968,1970,1369,1370,1984,1985,1986,1986,1987,1988,1970,1370,1984,1985,1988,1970,1970,1970,1972),
    (1968,1970,1970,1970,1984,1985,1986,1986,1987,1988,1970,1970,1984,1985,1988,1970,1970,1970,1972),
    (1992,1994,1994,1994,1995,1430,1430,1430,1995,1994,1994,1994,1995,1994,1996,1994,1994,1996,1996),
)
FAC={(34+x,14+y):v for y,row in enumerate(STAMP) for x,v in enumerate(row)
     if v and (34+x,14+y) not in CLIFF}
DOOR={(x,21) for x in (39,40,41)}
CAPS={"from_upper_slope":{(0,y) for y in (33,34,35)},"front_door":DOOR}
SEALED=set().union(*CAPS.values())
APPROACH=(BOX((1,11,33,36))|BOX((9,14,25,35))|BOX((11,24,23,29))|
          BOX((22,27,20,26))|BOX((25,40,22,28)))
PORCH=BOX((38,43,22,24))
LAWN=prior.trail.OVAL(39,27,10,7)
SLAB=BOX((14,17,26,27))
TREE_AT=((17,20),(29,28),(45,24))
TREES={(x+i,y+j):v for x,y in TREE_AT for j,row in enumerate(art.STAMPS["tree"]) for i,v in enumerate(row)}
DRY=(APPROACH|PORCH|LAWN)-CLIFF-BODY-SLAB-set(TREES)
MARKS={"west_slope_face":(1,34),"upper_slope_bend":(11,31),"slab_look":(12,24),
       "past_the_slab":(21,24),"high_ledge_turn":(26,21),"cliffside_lawn":(35,26),
       "station_shutter":(40,22),"right_lawn":(44,28),"near_lawn_rim":(40,33)}
EXPECTED=(0,13,21,30,38,42,51,51,52)


def at(q):
    return q[0]+q[1]*W


def geometry():
    g=[[0]*(W*H) for _ in range(3)]
    cabo.need(FAC.keys()<=BODY and not FAC.keys()&CLIFF and BODY&CLIFF and
              DOOR<=FAC.keys() and all(FAC[q]==1430 for q in DOOR)
              and not TREES.keys()&(FAC.keys()|CLIFF) and PORCH<=DRY,"invalid cliff embedding")
    for x,y in ALL:
        q=x,y
        i=at(q)
        floor=art.STREET if q in PORCH else art.DIRT if q in APPROACH else GRASS
        g[0][i]=floor[(x+3*y+x*y)%len(floor)]
        g[1][i]=CAP if q in SEALED else 0 if q in DRY else STONE
        g[2][i]=FAC.get(q,TREES.get(q,0))
    return g


def flood(g,p,start,omit=frozenset()):
    def allowed(q,d):
        return q in ALL and q not in omit and not any(l[at(q)] and p[l[at(q)]]&d for l in g)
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
    cabo.need(len(g)==3 and all(len(l)==W*H for l in g),"bad map plane")
    lo,mid,top=g
    p={int(k):v for k,v in r["passage"].items()}
    z={int(k):v for k,v in r["priority"].items()}
    scenery=FAC|TREES
    cabo.need(r["palette_id"]==1 and r["table_sha256"]==cabo.TABLE_HASHES and
              all(v in GRASS+art.DIRT+art.STREET and p.get(v)==z.get(v)==0 for v in lo)
              and all(v in (0,STONE,CAP) for v in mid) and p.get(STONE)==p.get(CAP)==15
              and all(v==0 or v in set(scenery.values()) and v in p and v in z for v in top),
              "unverified Kanto Outside palette")
    cabo.need({q for q in ALL if mid[at(q)]==CAP}==SEALED,"station shutter or upper trail opened")
    cabo.need(all(mid[at(q)]==STONE for q in CLIFF|SLAB) and
              all(top[at(q)]==0 for q in BODY&CLIFF),"rear cliff exposed or roof on solid bluff")
    cabo.need({q for q in ALL if top[at(q)]}==set(scenery) and
              all(top[at(q)]==v and mid[at(q)]==(CAP if q in DOOR else STONE)
                  for q,v in scenery.items()),"solid shell or tree mask changed")
    cabo.need({q for q in ALL if lo[at(q)] in art.STREET}==PORCH,"changed dry landing pad")
    start=MARKS["west_slope_face"]
    d=flood(g,p,start)
    plain={q for q in ALL if not any(l[at(q)] and p[l[at(q)]] for l in g)}
    cabo.need(set(d)==plain==DRY and not any(q[0] in (0,W-1) or q[1] in (0,H-1) for q in d),
              "stray path or open cliff edge")
    cabo.need(tuple(d[q] for q in MARKS.values())==EXPECTED and
              all(flood(g,p,q).get(start)==d[q] for q in MARKS.values()),"landmark route changed")
    cabo.need(MARKS["station_shutter"] not in flood(g,p,start,BOX((20,20,23,29))),
              "upper footpath is bypassed")
    return d


def previous_verified(s):
    cabo.need(s["geometry_sha256"]==PREV_SHA and s["caps"]==2
              and not (s["installed"] or s["station_2_built"] or s["paired_seam"] or s["transfers"]),
              "earlier cliffwalk changed or has active connection")


def pack_and_prove():
    _, old=prior.pack_and_prove()
    previous_verified(old)
    g=geometry()
    blob=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(blob).attrs
    t=cabo.table(m["@data"],3,W,H,3)
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and t==tuple(v for l in g for v in l),"detached exterior round-trip changed")
    d=verify([t[i*W*H:(i+1)*W*H] for i in range(3)],prior.trail.landing.gate.receipt())
    sha=cabo.sha(blob)
    cabo.need(sha!=prior.STATION_1_EXT_SHA,"Station 1 was reused as Station 2")
    return blob,{"size":[W,H],"dry_cells":len(d),"geometry_sha256":sha,"west_trail_sha256":PREV_SHA,
                 "reference_only":8053,"sealed_caps":len(CAPS),"facade_cells":len(FAC),
                 "cliff_contact_cells":len(BODY&CLIFF),"threshold_paving_cells":len(PORCH),
                 "steps_from_west":{k:d[q] for k,q in MARKS.items()},"matched_prior_alignment":False,
                 "lock_changes":0,"events":0,"actors":0,"allocations":0,"transfers":0,"encounters":0,
                 "interior":False,"station_enterable":False,"installed":False}


def schematic():
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="728" height="590">',
       '<rect width="728" height="590" fill="#233035"/>',
       '<text x="16" y="24" fill="#fff" font-size="17" font-family="sans-serif">PALDEA | Research Station 2 cliff-side exterior</text>']
    for x,y in sorted(ALL,key=lambda q:(q[1],q[0])):
        q=x,y
        c=("#d38d4e" if q in SEALED else "#424c58" if q in CLIFF else "#d9e6e7" if q in FAC
           else "#315747" if q in TREES else "#e2d5a6" if q in PORCH else
           "#b6a67e" if q in APPROACH and q in DRY else "#7fa065" if q in DRY else "#546264")
        s.append(f'<rect x="{16+12*x}" y="{41+12*y}" width="12" height="12" fill="{c}"/>')
    for name,(x,y) in MARKS.items():
        s.append(f'<circle cx="{22+12*x}" cy="{47+12*y}" r="4" fill="white"><title>{name}</title></circle>')
    s.extend(['<text x="16" y="579" fill="#f0f2df" font-size="13" font-family="sans-serif">'
              'Orange: sealed | Pale: facade and porch | Dark slate: continuous cliff | No linked entrance</text>','</svg>'])
    return "\n".join(s)+"\n"


class Exterior(unittest.TestCase):
    def mutate(self,l,q,v,msg):
        g=geometry()
        g[l][at(q)]=v
        with self.assertRaisesRegex(ValueError,msg):
            verify(g,prior.trail.landing.gate.receipt())

    def test_distinct_two_way_exterior(self):
        a=pack_and_prove()
        self.assertEqual(a,pack_and_prove())
        self.assertEqual((a[1]["dry_cells"],a[1]["steps_from_west"]["station_shutter"]),(414,51))
        self.assertFalse(a[1]["station_enterable"])

    def test_shutter_and_trail_stay_closed(self):
        self.mutate(1,(40,21),0,"shutter")
        self.mutate(1,(0,34),0,"shutter")

    def test_cliff_and_outer_bay_stay_solid(self):
        self.mutate(1,(50,18),0,"rear cliff")
        self.mutate(2,(50,18),1960,"rear cliff")

    def test_facing_uses_collision_not_decor_only(self):
        self.mutate(1,(40,17),0,"shell or tree")
        self.mutate(2,(40,17),0,"shell or tree")

    def test_no_unverified_lawn_opening_or_paving(self):
        self.mutate(1,(57,36),0,"stray path")
        self.mutate(0,(40,22),GRASS[0],"landing pad")

    def test_previous_never_assumed_connected(self):
        _, old=prior.pack_and_prove()
        previous_verified(old)
        for fake in ({"paired_seam":True},{"transfers":1},{"station_2_built":True}):
            with self.assertRaisesRegex(ValueError,"earlier cliffwalk"):
                previous_verified(old|fake)

    def test_schematic_does_not_embed_media(self):
        s=schematic()
        self.assertIn("No linked entrance",s)
        self.assertNotIn("<image",s)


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
        (a.out/"Research-Station-2-Exterior-QA.rxdata").write_bytes(blob)
        (a.out/"Research-Station-2-Exterior-Collision.svg").write_text(schematic(),encoding="utf-8")
        (a.out/"receipt.json").write_text(json.dumps(stats,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13U_STATION_2_CLIFF_EXTERIOR_OK "+json.dumps(stats,sort_keys=True))
