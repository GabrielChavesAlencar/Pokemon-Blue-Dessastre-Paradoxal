"""A13q: first stream and rocky descending trail before Station 1 (detached)."""
from collections import deque
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13p_area_zero_clearance as landing

cabo,art,BOX=landing.cabo,landing.art,landing.BOX
OVAL=landing.shapes.ellipse
W,H=63,41
STONE,CAP,WATER=art.STONE,art.CAP,96
GRASS=landing.GRASS
LANDING_SHA="67cbe5509b10ddcf8b1b200e2fe1accd632e8ca275bc88365bde7948cd83a062"
ALL=BOX((0,W-1,0,H-1))
CAPS={"east_seam_face":{(W-1,y) for y in (27,28,29)},
      "lower_approach_face":{(x,H-1) for x in (10,11,12)}}
BLOCKS=set().union(*CAPS.values())
EAST=(BOX((52,61,27,29))|BOX((46,55,26,31))|BOX((46,49,22,28))|
      BOX((40,48,22,25))|OVAL(48,29,7,6))
CROSS=BOX((36,39,22,24))
STREAM=BOX((36,39,1,39))-CROSS
WEST=(BOX((30,35,22,24))|BOX((29,33,15,24))|BOX((24,32,14,17))|OVAL(26,16,6,4)|
      BOX((22,26,16,23))|BOX((17,24,22,25))|BOX((15,19,24,31))|BOX((10,17,29,33))|
      BOX((9,14,32,37))|BOX((10,12,36,39)))
SLOPE=BOX((15,19,24,31))|BOX((10,17,29,33))|BOX((9,14,32,37))|BOX((10,12,36,39))
DIRT=CROSS|SLOPE|BOX((29,33,15,24))
TREE_AT=((49,23),(22,18),(13,26),(55,32),(30,10))
TREES={(x+i,y+j):t for x,y in TREE_AT for j,row in enumerate(art.STAMPS["tree"]) for i,t in enumerate(row)}
BOULDERS={(27,15),(17,26),(54,25),(31,18)}
DRY=(EAST|WEST|CROSS)-set(TREES)-BOULDERS
MARKS={"east_closed_face":(61,28),"upper_turf":(48,27),"near_bank":(40,23),
       "ford":(38,23),"far_bank":(35,23),"first_bend":(31,17),"cliff_view":(24,17),
       "rocky_turn":(23,23),"lower_shelf":(17,29),"before_station_limit":(11,39)}
EXPECTED=(0,14,26,28,31,41,48,51,63,79)


def index(q):
    return q[0]+W*q[1]


def geometry():
    g=[[0]*(W*H) for _ in range(3)]
    cabo.need(not STREAM&(DRY|BLOCKS|set(TREES)) and not BLOCKS&DRY,"invalid west trail footprint")
    for x,y in ALL:
        q=x,y
        i=index(q)
        land=art.DIRT if q in DIRT else GRASS
        g[0][i]=WATER if q in STREAM else land[(x+3*y+x*y)%len(land)]
        g[1][i]=CAP if q in BLOCKS else 0 if q in DRY or q in STREAM else STONE
        g[2][i]=TREES.get(q,0)
    return g


def flood(planes,p,seed,skip=frozenset()):
    def clear(q, bit):
        return q in ALL and q not in skip and not any(
            layer[index(q)] and p[layer[index(q)]]&bit for layer in planes
        )
    if not clear(seed,15):
        return {}
    got={seed:0}
    pending=deque([seed])
    while pending:
        a=pending.popleft()
        for dx,dy,d,e in cabo.DIR:
            b=a[0]+dx,a[1]+dy
            if b not in got and clear(a,d) and clear(b,e):
                got[b]=got[a]+1
                pending.append(b)
    return got


def receipts():
    return (landing.gate.receipt(),
            cabo.json_read(cabo.HERE/"paldea_lighthouse_palette_receipt.json"))


def verify(planes,dry_receipt,water_receipt):
    cabo.need(len(planes)==3 and all(len(l)==W*H for l in planes),"wrong passage or plane size")
    lo,mid,top=planes
    p={int(k):v for k,v in dry_receipt["passage"].items()}
    z={int(k):v for k,v in dry_receipt["priority"].items()}
    cabo.need(dry_receipt["palette_id"]==water_receipt["palette_slot"]==1
              and water_receipt["palette_name"]=="Outside"
              and dry_receipt["table_sha256"]==cabo.TABLE_HASHES
              and water_receipt["pass_table_sha256"]==cabo.TABLE_HASHES["@passages"]
              and water_receipt["used_passage_nibbles"].get(str(WATER))==15,
              "water and land masks not verified")
    p[WATER]=15
    cabo.need(all(t==WATER or t in GRASS+art.DIRT and p.get(t)==z.get(t)==0 for t in lo)
              and all(t in (0,STONE,CAP) for t in mid) and p.get(STONE)==p.get(CAP)==15
              and all(t==0 or t in set(TREES.values()) and p.get(t)==15 for t in top),
              "unverified graphics or masks")
    cabo.need({q for q in ALL if lo[index(q)]==WATER}==STREAM
              and all(lo[index(q)] in art.DIRT and not mid[index(q)] and not top[index(q)] for q in CROSS),
              "ford must stay dry and water must stay sealed")
    cabo.need({q for q in ALL if mid[index(q)]==CAP}==BLOCKS,"an endpoint was opened")
    cabo.need({q for q in ALL if top[index(q)]}==set(TREES)
              and all(top[index(q)]==tile and mid[index(q)]==STONE for q,tile in TREES.items())
              and all(mid[index(q)]==STONE for q in BOULDERS),"rocky trail obstacles changed")
    start,end=MARKS["east_closed_face"],MARKS["before_station_limit"]
    d=flood(planes,p,start)
    independently_dry={q for q in ALL if not any(l[index(q)] and p[l[index(q)]] for l in planes)}
    cabo.need(set(d)==independently_dry==DRY
              and all(q[0] not in (0,W-1) and q[1] not in (0,H-1) for q in d),
              "lost trail contact or opened an edge")
    cabo.need(tuple(d[q] for q in MARKS.values())==EXPECTED and
              all(flood(planes,p,q).get(start)==d[q] for q in MARKS.values()),"landmark distances changed")
    without_ford=flood(planes,p,start,CROSS)
    reverse_without_ford=flood(planes,p,end,CROSS)
    cabo.need(set(without_ford)==EAST&DRY and set(reverse_without_ford)==WEST&DRY,
              "wind-around river shortcut or dead water bank")
    return d


def verify_previous_geometry(old):
    refs=landing.CAPS["closed_west_trail"]
    start=MARKS["east_closed_face"]
    after=landing.MARKS["closed_west_face"]
    cabo.need(old["geometry_sha256"]==LANDING_SHA and old["sealed_caps"]==2 and not old["transfers"]
              and {y for x,y in refs if x==0}=={y for x,y in CAPS["east_seam_face"] if x==W-1}=={27,28,29}
              and start==(W-2,28) and after==(1,28),
              "sealed candidate contact does not match previous cap")


def pack_and_prove():
    # This validates the neighboring cap but never writes or links the earlier map.
    _, prior=landing.pack_and_prove()
    verify_previous_geometry(prior)
    g=geometry()
    blob=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(blob).attrs
    planes=cabo.table(m["@data"],3,W,H,3)
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and planes==tuple(v for layer in g for v in layer),"detached RXDATA mismatch")
    verified=verify([planes[j*W*H:(j+1)*W*H] for j in range(3)],*receipts())
    return blob,{"size":[W,H],"dry_cells":len(verified),"blocked_stream_cells":len(STREAM),
                 "dry_ford_cells":len(CROSS),"reference_only":[8051,8052],
                 "both_ends_sealed":True,"paired_closed_lane_rows":[27,28,29],
                 "steps_from_east":{name:verified[q] for name,q in MARKS.items()},
                 "upstream_arrival_sha256":LANDING_SHA,"geometry_sha256":cabo.sha(blob),
                 "station_built":False,"water_travel":False,"installed":False,"transfers":0,
                 "allocations":0,"events":0,"actors":0,"encounters":0}


def schematic():
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="792" height="583">',
       '<rect width="792" height="583" fill="#19262e"/>',
       '<text x="16" y="24" fill="#fff" font-size="17" font-family="sans-serif">PALDEA | First ford and rocky trail</text>']
    for x,y in sorted(ALL,key=lambda q:(q[1],q[0])):
        q=x,y
        color=("#d58248" if q in BLOCKS else "#30594f" if q in TREES else "#407d9c" if q in STREAM
               else "#eadb9a" if q in CROSS else "#c4ac73" if q in DIRT and q in DRY else
               "#81a461" if q in DRY else "#53616a")
        s.append(f'<rect x="{16+12*x}" y="{42+12*y}" width="12" height="12" fill="{color}"/>')
    for name,(x,y) in MARKS.items():
        s.append(f'<circle cx="{22+12*x}" cy="{48+12*y}" r="4" fill="#f6f5e9"><title>{name}</title></circle>')
    s.extend(['<text x="16" y="557" fill="#e8eddc" font-size="14" font-family="sans-serif">'
              'Blue: blocked stream | Yellow: dry ford | Orange: sealed endpoints | No station or warp</text>','</svg>'])
    return "\n".join(s)+"\n"


class Trail(unittest.TestCase):
    def mutate(self,l,q,v,phrase):
        g=geometry()
        g[l][index(q)]=v
        with self.assertRaisesRegex(ValueError,phrase):
            verify(g,*receipts())

    def test_detached_map_round_trip(self):
        original=pack_and_prove()
        self.assertEqual(original,pack_and_prove())
        s=original[1]
        self.assertEqual((s["dry_cells"],s["dry_ford_cells"],s["blocked_stream_cells"]),(430,12,144))
        self.assertEqual(s["steps_from_east"]["before_station_limit"],79)

    def test_matching_neighbor_only_geometry(self):
        _, old=landing.pack_and_prove()
        verify_previous_geometry(old)
        for delta in ({"transfers":1},{"geometry_sha256":"different"},{"sealed_caps":1}):
            with self.assertRaisesRegex(ValueError,"does not match"):
                verify_previous_geometry(old|delta)

    def test_ends_are_not_warps_or_open_edges(self):
        self.mutate(1,(62,28),0,"endpoint was opened")
        self.mutate(1,(11,40),0,"endpoint was opened")

    def test_no_waterway_change(self):
        self.mutate(0,(38,21),art.DIRT[0],"ford must stay")
        self.mutate(0,(38,23),WATER,"ford must stay")

    def test_no_midplane_bridge_or_cutover(self):
        self.mutate(1,(38,23),STONE,"ford must stay")
        self.mutate(1,(23,26),0,"lost trail contact")

    def test_keep_tree_and_boulder_obstacles(self):
        self.mutate(2,TREE_AT[0],0,"obstacles changed")
        self.mutate(1,(17,26),0,"obstacles changed")

    def test_bad_water_mask_refused(self):
        a,b=receipts()
        with self.assertRaisesRegex(ValueError,"water and land masks"):
            verify(geometry(),a,b|{"used_passage_nibbles":{"96":0}})

    def test_diagram_without_external_media(self):
        s=schematic()
        self.assertNotIn("<image",s)
        self.assertIn("No station or warp",s)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,help="new directory for detached artifacts")
    a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Trail))
    if not r.wasSuccessful() or r.testsRun!=8:
        raise SystemExit(1)
    blob,stats=pack_and_prove()
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/"Area-Zero-West-Trail-QA.rxdata").write_bytes(blob)
        (a.out/"Area-Zero-West-Trail-Collision.svg").write_text(schematic(),encoding="utf-8")
        (a.out/"receipt.json").write_text(json.dumps(stats,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13Q_FORD_AND_CLIFF_TRAIL_OK "+json.dumps(stats,sort_keys=True))
