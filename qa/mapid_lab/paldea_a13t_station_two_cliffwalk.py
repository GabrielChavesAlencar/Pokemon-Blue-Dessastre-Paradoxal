"""A13t: detached outdoor ledge toward Station 2, not an active transition."""
from collections import deque
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13s_station_one_interior as last

cabo=last.cabo
exterior=last.exterior
trail=exterior.trail
art=trail.art
BOX=trail.BOX
W,H=65,46
STONE,CAP=art.STONE,art.CAP
GRASS=trail.GRASS
STATION_1_ROOM_SHA="a8acaec42de3d69ec7f316c0f06d89e11f01c2ef9810fed66118697bd0dca967"
STATION_1_EXT_SHA=last.EXT_SHA
ALL=BOX((0,W-1,0,H-1))
CAPS={"upstream_placeholder":{(x,0) for x in (12,13,14)},
      "before_station_two":{(x,H-1) for x in (22,23,24)}}
BLOCKS=set().union(*CAPS.values())
STARTSIDE=BOX((12,14,1,10))|BOX((11,22,9,13))|BOX((19,28,10,15))
SPUR=BOX((12,20,13,18))|trail.OVAL(14,16,5,3)
RIGHT_TURN=BOX((26,36,11,15))|BOX((33,37,14,23))
SHELTER=BOX((36,50,18,25))
SLOPE=(BOX((48,52,20,28))|BOX((43,51,26,30))|BOX((39,45,28,34))|
       BOX((34,41,32,35))|BOX((29,36,34,38))|BOX((23,32,37,40))|BOX((22,25,39,44)))
SLAB=BOX((22,24,11,12))
PILLARS=(BOX((39,40,18,21)),BOX((44,45,22,25)))
TREE_AT=((29,36),(49,27),(17,17))
TREES={(x+i,y+j):v for x,y in TREE_AT for j,row in enumerate(art.STAMPS["tree"]) for i,v in enumerate(row)}
DRY=(STARTSIDE|SPUR|RIGHT_TURN|SHELTER|SLOPE)-SLAB-set().union(*PILLARS)-set(TREES)
SHELTER_CAPES=(BOX((36,50,16,17))|BOX((36,42,26,27)))-DRY
MARKS={"upper_face":(13,1),"slab_approach":(19,11),"rocky_spur":(15,16),
       "right_turn":(31,13),"shelter_entrance":(37,20),"between_pillars":(42,22),
       "far_wall_foot":(47,23),"upper_slope":(48,28),"lower_slope":(41,32),
       "large_tree_bend":(32,37),"before_station_2":(23,44)}
EXPECTED=(0,16,17,30,43,50,58,62,63,77,93)


def index(q):
    return q[0]+q[1]*W


def geometry():
    g=[[0]*(W*H) for _ in range(3)]
    cabo.need(not BLOCKS&DRY and not set(TREES)&(SLAB|set().union(*PILLARS)),
              "overlapping dry landmarks")
    for x,y in ALL:
        q=x,y
        i=index(q)
        floor=art.STREET if q in SHELTER else art.DIRT if q in SLOPE else GRASS
        g[0][i]=floor[(x+4*y+x*y)%len(floor)]
        g[1][i]=CAP if q in BLOCKS else 0 if q in DRY else STONE
        g[2][i]=TREES.get(q,0)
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
    cabo.need(len(g)==3 and all(len(l)==W*H for l in g),"bad map dimensions")
    lo,mid,top=g
    p={int(k):v for k,v in r["passage"].items()}
    z={int(k):v for k,v in r["priority"].items()}
    cabo.need(r["palette_id"]==1 and r["table_sha256"]==cabo.TABLE_HASHES
              and all(t in GRASS+art.STREET+art.DIRT and p.get(t)==z.get(t)==0 for t in lo)
              and all(t in (0,STONE,CAP) for t in mid) and p.get(STONE)==p.get(CAP)==15
              and all(t==0 or t in set(TREES.values()) and p.get(t)==15 for t in top),
              "inadmissible Kanto Outside tile")
    cabo.need({q for q in ALL if mid[index(q)]==CAP}==BLOCKS,"opened a transition cap")
    cabo.need({q for q in ALL if lo[index(q)] in art.STREET}==SHELTER and
              all(mid[index(q)]==STONE for q in SLAB|set().union(*PILLARS)|SHELTER_CAPES),
              "slab, pillars or covered shelf changed")
    cabo.need({q for q in ALL if top[index(q)]}==set(TREES) and
              all(top[index(q)]==v and mid[index(q)]==STONE for q,v in TREES.items()),
              "tree silhouettes cannot be walked through")
    start,end=MARKS["upper_face"],MARKS["before_station_2"]
    d=flood(g,p,start)
    explicit={q for q in ALL if all(not l[index(q)] or p[l[index(q)]]==0 for l in g)}
    cabo.need(set(d)==explicit==DRY and
              not any(q[0] in (0,W-1) or q[1] in (0,H-1) for q in d),"a rim opened or walkable cells disconnected")
    cabo.need(tuple(d[q] for q in MARKS.values())==EXPECTED
              and all(flood(g,p,q).get(start)==d[q] for q in MARKS.values()),"trail distances changed")
    without_shelter=flood(g,p,start,BOX((42,42,18,25)))
    without_slope=flood(g,p,start,BOX((39,45,31,31)))
    cabo.need(end not in without_shelter and MARKS["rocky_spur"] in without_shelter
              and end not in without_slope and MARKS["far_wall_foot"] in without_slope,
              "rocky spur or accidental cave bypasses the main walk")
    return d


def prove_old_and_reserve():
    _, old=last.pack_and_prove()
    cabo.need(old["geometry_sha256"]==STATION_1_ROOM_SHA and old["exterior_sha256"]==STATION_1_EXT_SHA
              and old["transfers"]==0 and not old["interior_installed"],"Station 1 must stay detached")
    reg=cabo.json_read(cabo.HERE/"extended_registry.json")
    ids=cabo.validate(reg)
    cat=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
    key="paldea:sv:research_station_2"
    row=reg["maps"].get(key,{})
    cabo.need(cat["owner"]=="paldea" and ids.get(8053)==key
              and (row.get("owner"),row.get("state"),row.get("evidence"))==("paldea","reserved",cabo.PLAN)
              and [v for v in cat["maps"] if v["id"]==8053 or v["key"]==key]==[
                  {"id":8053,"key":key,"name":"Estação de pesquisa 2","source_code":"named_area","state":"reference_only"}],
              "Station 2 reserved reference changed")


def pack_and_prove():
    prove_old_and_reserve()
    g=geometry()
    blob=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(blob).attrs
    t=cabo.table(m["@data"],3,W,H,3)
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and t==tuple(v for l in g for v in l),"map did not round-trip or has active data")
    d=verify([t[i*W*H:(i+1)*W*H] for i in range(3)],trail.landing.gate.receipt())
    return blob,{"size":[W,H],"dry_cells":len(d),"geometry_sha256":cabo.sha(blob),"caps":len(CAPS),
                 "stone_slab_cells":len(SLAB),"stone_pillar_cells":sum(map(len,PILLARS)),
                 "covered_passage_dry_cells":len(SHELTER&DRY),"steps_from_upper":{n:d[q] for n,q in MARKS.items()},
                 "station_1_exterior_sha256":STATION_1_EXT_SHA,"station_1_interior_sha256":STATION_1_ROOM_SHA,
                 "reference_only":[8052,8053],"paired_seam":False,"cave_side_exit":False,"station_2_built":False,
                 "outdoor":True,"allocations":0,"events":0,"encounters":0,"actors":0,"transfers":0,"installed":False}


def schematic():
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="812" height="630">',
       '<rect width="812" height="630" fill="#253034"/>',
       '<text x="16" y="24" fill="#fff" font-size="17" font-family="sans-serif">PALDEA | Covered cliffwalk before Station 2</text>']
    for x,y in sorted(ALL,key=lambda q:(q[1],q[0])):
        q=x,y
        c=("#db9b55" if q in BLOCKS else "#305547" if q in TREES else "#383f4b" if q in SLAB|set().union(*PILLARS)
           else "#9eafbf" if q in SHELTER&DRY else "#c7ab7e" if q in SLOPE&DRY else
           "#88ad6c" if q in DRY else "#515d62")
        s.append(f'<rect x="{16+12*x}" y="{40+12*y}" width="12" height="12" fill="{c}"/>')
    for name,(x,y) in MARKS.items():
        s.append(f'<circle cx="{22+12*x}" cy="{46+12*y}" r="4" fill="white"><title>{name}</title></circle>')
    s.extend(['<text x="16" y="614" fill="#f0f3db" font-size="13" font-family="sans-serif">'
              'Blue-grey: covered path | Sand: slope | Orange: sealed | No station building or connection</text>','</svg>'])
    return "\n".join(s)+"\n"


class Transition(unittest.TestCase):
    def mutate(self,l,q,v,err):
        p=geometry()
        p[l][index(q)]=v
        with self.assertRaisesRegex(ValueError,err):
            verify(p,trail.landing.gate.receipt())

    def test_rxdata_two_way_outdoor_transition(self):
        a=pack_and_prove()
        self.assertEqual(a,pack_and_prove())
        self.assertEqual((a[1]["dry_cells"],a[1]["steps_from_upper"]["before_station_2"]),(530,93))
        self.assertFalse(a[1]["paired_seam"])

    def test_stone_slab_and_pillars(self):
        self.mutate(1,(23,11),0,"pillars")
        self.mutate(1,(44,23),0,"pillars")

    def test_closed_ends(self):
        self.mutate(1,(13,0),0,"transition cap")
        self.mutate(1,(23,45),0,"transition cap")

    def test_no_new_cave_side_exit(self):
        self.mutate(1,(52,30),0,"rim opened")
        self.mutate(1,(8,16),0,"rim opened")

    def test_no_tree_shortcut(self):
        self.mutate(1,TREE_AT[0],0,"tree silhouettes")

    def test_use_outdoor_ground_for_shelter_not_reciprocal_room(self):
        self.mutate(0,(42,22),art.DIRT[0],"covered shelf")
        self.mutate(0,(42,22),96,"inadmissible Kanto")

    def test_diagram_has_no_ripped_media(self):
        s=schematic()
        self.assertIn("No station building or connection",s)
        self.assertNotIn("<image",s)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,help="new directory for detached artifacts")
    a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Transition))
    if not r.wasSuccessful() or r.testsRun!=7:
        raise SystemExit(1)
    blob,stats=pack_and_prove()
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/"Area-Zero-Two-Station-Cliffwalk-QA.rxdata").write_bytes(blob)
        (a.out/"Area-Zero-Two-Station-Cliffwalk-Collision.svg").write_text(schematic(),encoding="utf-8")
        (a.out/"receipt.json").write_text(json.dumps(stats,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13T_STATION_TWO_OUTDOOR_APPROACH_OK "+json.dumps(stats,sort_keys=True))
