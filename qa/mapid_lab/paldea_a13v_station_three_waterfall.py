"""A13v: original waterfall and river crossing on the walk from Station 2 to 3."""
from collections import deque
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13u_station_two_exterior as station

cabo,art,BOX=station.cabo,station.art,station.BOX
trail=station.prior.trail
GRASS=trail.GRASS
STONE,CAP,WATER=art.STONE,art.CAP,trail.WATER
W,H=66,45
UPSTREAM_SHA="246588c04656b6027030748544c1231960dc2fcc5a3297abb4472c6146c7b0df"
ALL=BOX((0,W-1,0,H-1))
CAPS={"upper_station_2_side":{(x,0) for x in (11,12,13)},"lower_station_3_side":{(x,H-1) for x in (45,46,47)}}
SEALED=set().union(*CAPS.values())
UPPER=(BOX((11,13,1,10))|BOX((11,22,8,12))|BOX((20,24,10,17))|
       BOX((23,33,15,19))|BOX((31,36,17,22))|BOX((34,45,19,22)))
CROSS=BOX((32,36,23,28))
RIVER=BOX((1,64,23,28))-CROSS
FALL=BOX((52,56,5,15))|BOX((53,58,14,22))
LOWER=(BOX((32,37,29,34))|BOX((34,49,31,37))|trail.OVAL(45,33,9,4)|
       BOX((45,48,36,42))|BOX((45,47,41,43)))
BIG_TREE={(43+x,31+y):v for y,r in enumerate(art.STAMPS["tree"]) for x,v in enumerate(r)}
BOULDERS={(48,31),(49,32),(49,33),(36,34),(42,36)}
DRY=(UPPER|CROSS|LOWER)-BIG_TREE.keys()-BOULDERS
WET=RIVER|FALL
MARKS={"upper_side":(12,1),"start_bend":(17,10),"near_slope":(22,15),
       "rock_shelf":(28,17),"waterfall_look":(44,20),"north_bank":(34,22),
       "ford":(34,25),"south_bank":(34,29),"large_tree_west":(41,34),
       "large_tree_east":(46,34),"before_station_three":(46,43)}
EXPECTED=(0,14,24,32,51,43,46,50,62,67,76)


def at(q):
    return q[0]+q[1]*W


def geometry():
    g=[[0]*(W*H) for _ in range(3)]
    cabo.need(not WET&(DRY|SEALED|BIG_TREE.keys()) and not DRY&SEALED and
              {(x,23) for x in (53,54,55,56,57,58)}<=RIVER,
              "invalid visual water catchment or caps")
    for x,y in ALL:
        q=x,y
        i=at(q)
        floor=art.DIRT if q in UPPER|CROSS else GRASS
        g[0][i]=WATER if q in WET else floor[(x+3*y+x*y)%len(floor)]
        g[1][i]=CAP if q in SEALED else 0 if q in DRY|WET else STONE
        g[2][i]=BIG_TREE.get(q,0)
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


def verify(g,land,water):
    cabo.need(len(g)==3 and all(len(l)==W*H for l in g),"bad map layers")
    lo,mid,top=g
    p={int(k):v for k,v in land["passage"].items()}
    z={int(k):v for k,v in land["priority"].items()}
    cabo.need(land["palette_id"]==water["palette_slot"]==1 and water["palette_name"]=="Outside" and
              land["table_sha256"]==cabo.TABLE_HASHES and water["pass_table_sha256"]==cabo.TABLE_HASHES["@passages"]
              and water["used_passage_nibbles"].get(str(WATER))==15,"water and land masks not verified")
    p[WATER]=15
    cabo.need(all(v==WATER or v in GRASS+art.DIRT and p.get(v)==z.get(v)==0 for v in lo)
              and all(v in (0,STONE,CAP) for v in mid) and p.get(STONE)==p.get(CAP)==15
              and all(v==0 or v in set(BIG_TREE.values()) and p.get(v)==15 for v in top),
              "not Kanto Outside palette")
    cabo.need({q for q in ALL if mid[at(q)]==CAP}==SEALED,"opened transition cap")
    cabo.need({q for q in ALL if lo[at(q)]==WATER}==WET and
              all(lo[at(q)] in art.DIRT and mid[at(q)]==top[at(q)]==0 for q in CROSS),
              "changed watershed or dry crossing")
    cabo.need({q for q in ALL if top[at(q)]}==set(BIG_TREE) and
              all(top[at(q)]==v and mid[at(q)]==STONE for q,v in BIG_TREE.items())
              and all(mid[at(q)]==STONE for q in BOULDERS),"removed tree or rock blockade")
    start,end=MARKS["upper_side"],MARKS["before_station_three"]
    d=flood(g,p,start)
    exact={q for q in ALL if not any(l[at(q)] and p[l[at(q)]] for l in g)}
    cabo.need(set(d)==exact==DRY and not any(q[0] in (0,W-1) or q[1] in (0,H-1) for q in d),
              "open boundary, cave bypass or disconnected bank")
    cabo.need(tuple(d[q] for q in MARKS.values())==EXPECTED and
              all(flood(g,p,q).get(start)==d[q] for q in MARKS.values()),"unexpected route lengths")
    cabo.need(set(flood(g,p,start,CROSS))==UPPER&DRY and
              set(flood(g,p,end,CROSS))==LOWER&DRY,"water bypasses the single crossing")
    return d


def protect_old(old):
    cabo.need(old["geometry_sha256"]==UPSTREAM_SHA and old["sealed_caps"]==2 and
              not any(old[k] for k in ("station_enterable","interior","matched_prior_alignment","installed","transfers")),
              "Station 2 exterior or closed gates changed")
    reg=cabo.json_read(cabo.HERE/"extended_registry.json")
    ids=cabo.validate(reg)
    cat=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
    key="paldea:sv:research_station_3"
    row=reg["maps"].get(key,{})
    cabo.need(cat["owner"]=="paldea" and ids.get(8054)==key
              and (row.get("owner"),row.get("state"),row.get("evidence"))==("paldea","reserved",cabo.PLAN)
              and [v for v in cat["maps"] if v["id"]==8054 or v["key"]==key]==[
                  {"id":8054,"key":key,"name":"Estação de pesquisa 3","source_code":"named_area","state":"reference_only"}],
              "Station 3 reservation changed")


def pack_and_prove():
    _, old=station.pack_and_prove()
    protect_old(old)
    g=geometry()
    blob=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(blob).attrs
    raw=cabo.table(m["@data"],3,W,H,3)
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and raw==tuple(v for l in g for v in l),"detached route map failed round-trip")
    d=verify([raw[i*W*H:(i+1)*W*H] for i in range(3)],*trail.receipts())
    return blob,{"size":[W,H],"dry_cells":len(d),"geometry_sha256":cabo.sha(blob),
                 "upstream_exterior_sha256":UPSTREAM_SHA,"river_tiles":len(RIVER),"fall_tiles":len(FALL),
                 "dry_ford_tiles":len(CROSS),"sole_crossing":True,"sealed_caps":len(CAPS),
                 "steps_from_upper":{n:d[q] for n,q in MARKS.items()},"reference_only":[8053,8054],
                 "linked_seam":False,"secret_cave_created":False,"station_3_built":False,"water_traversal":False,
                 "map_allocations":0,"actors":0,"events":0,"transfers":0,"encounters":0,"installed":False}


def diagram():
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="830" height="615">',
       '<rect width="830" height="615" fill="#223238"/>',
       '<text x="16" y="24" fill="#fff" font-size="16" font-family="sans-serif">PALDEA | Waterfall path below Research Station 2</text>']
    for x,y in sorted(ALL,key=lambda q:(q[1],q[0])):
        q=x,y
        c=("#d49255" if q in SEALED else "#72b3c8" if q in FALL else "#477997" if q in RIVER
           else "#eadb9c" if q in CROSS else "#315745" if q in BIG_TREE else "#b4a37a" if q in UPPER and q in DRY
           else "#88a96e" if q in DRY else "#4c5963")
        s.append(f'<rect x="{16+12*x}" y="{40+12*y}" width="12" height="12" fill="{c}"/>')
    for name,(x,y) in MARKS.items():
        s.append(f'<circle cx="{22+12*x}" cy="{46+12*y}" r="4" fill="white"><title>{name}</title></circle>')
    s.extend(['<text x="16" y="596" fill="#f0f2df" font-size="13" font-family="sans-serif">'
              'Light blue: waterfall | Blue: blocked river | Yellow: dry ford | Orange: sealed</text>','</svg>'])
    return "\n".join(s)+"\n"


class Falls(unittest.TestCase):
    def mutate(self,l,q,v,msg):
        g=geometry()
        g[l][at(q)]=v
        with self.assertRaisesRegex(ValueError,msg):
            verify(g,*trail.receipts())

    def test_rxdata_and_distinct_two_way_valley(self):
        a=pack_and_prove()
        self.assertEqual(a,pack_and_prove())
        self.assertEqual((a[1]["dry_cells"],a[1]["river_tiles"],a[1]["fall_tiles"],a[1]["dry_ford_tiles"]),
                         (427,354,101,30))
        self.assertEqual(a[1]["steps_from_upper"]["before_station_three"],76)

    def test_caps_closed(self):
        self.mutate(1,(12,0),0,"opened transition cap")
        self.mutate(1,(46,44),0,"opened transition cap")

    def test_waterfall_ford_not_swim_or_bridge(self):
        self.mutate(0,(54,15),art.DIRT[0],"watershed")
        self.mutate(0,(34,25),WATER,"watershed")
        self.mutate(1,(34,25),STONE,"watershed")

    def test_no_side_cave_mouth(self):
        self.mutate(1,(55,33),0,"cave bypass")
        self.mutate(1,(49,33),0,"rock blockade")

    def test_tree_keeps_ground_mask(self):
        self.mutate(1,(43,31),0,"tree or rock blockade")
        self.mutate(2,(43,31),0,"tree or rock blockade")

    def test_no_arbitrary_water_override(self):
        land,water=trail.receipts()
        with self.assertRaisesRegex(ValueError,"not verified"):
            verify(geometry(),land,water|{"used_passage_nibbles":{"96":0}})

    def test_schematic_does_not_embed_media(self):
        s=diagram()
        self.assertIn("blocked river",s)
        self.assertNotIn("<image",s)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,help="new directory for detached artifacts")
    a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Falls))
    if not r.wasSuccessful() or r.testsRun!=7:
        raise SystemExit(1)
    blob,stats=pack_and_prove()
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/"Area-Zero-Waterfall-Path-QA.rxdata").write_bytes(blob)
        (a.out/"Area-Zero-Waterfall-Path-Collision.svg").write_text(diagram(),encoding="utf-8")
        (a.out/"receipt.json").write_text(json.dumps(stats,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13V_STATION_3_WATERFALL_APPROACH_OK "+json.dumps(stats,sort_keys=True))
