"""A13x: detached outer gravel apron and physically sealed main cavern mouth."""
from collections import deque
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13w_station_three_exterior as station

cabo,art,BOX=station.cabo,station.art,station.BOX
OVAL=station.prior.trail.OVAL
GRASS=station.GRASS
STONE,CAP=art.STONE,art.CAP
W,H=58,38
STATION_SHA="1ed5bade5fdca2c7f3e7eb88968e958b885a9409832e4e915675a8fb9eef6ea4"
ALL=BOX((0,W-1,0,H-1))
FACE=BOX((10,48,1,13))|BOX((9,17,13,23))|BOX((41,50,13,22))
ARCH=OVAL(29,12,9,6)&FACE
ARCH_BLOCK=OVAL(29,12,6,4)&FACE
ARCH_LIP=ARCH-ARCH_BLOCK
CAPS={"opposite_station_placeholder":{(x,H-1) for x in (28,29,30)},
      "sealed_main_cavern_mouth":ARCH_BLOCK}
SEALED=set().union(*CAPS.values())
MEADOW=OVAL(29,26,15,7)
GRAVEL=BOX((26,31,29,36))|BOX((24,34,15,29))|BOX((26,32,14,17))
ROCKS=BOX((19,22,21,23))|BOX((36,39,24,26))|{(44,26)}
TREE_AT=((13,24),(41,24))
TREES={(x+i,y+j):v for x,y in TREE_AT for j,row in enumerate(art.STAMPS["tree"]) for i,v in enumerate(row)}
DRY=(MEADOW|GRAVEL)-FACE-ROCKS-TREES.keys()
MARKS={"station_facing_side":(29,36),"open_meadow":(29,30),"central_gravel":(29,25),
       "left_rock_shoulder":(24,22),"right_rock_shoulder":(35,23),"neck":(29,18),
       "closed_mouth_front":(29,14)}
EXPECTED=(0,6,11,19,19,18,22)


def at(q):
    return q[0]+q[1]*W


def geometry():
    g=[[0]*(W*H) for _ in range(3)]
    cabo.need(not ARCH_BLOCK&DRY and ARCH_BLOCK<=FACE and
              {(x,13) for x in (27,28,29,30,31)}<=ARCH_BLOCK and
              not TREES.keys()&(ROCKS|FACE) and not DRY&SEALED,"invalid closed rock lip")
    for x,y in ALL:
        q=(x,y)
        i=at(q)
        ground=art.DIRT if q in GRAVEL|ARCH_LIP else GRASS
        g[0][i]=ground[(x+3*y+x*y)%len(ground)]
        g[1][i]=CAP if q in SEALED else 0 if q in DRY else STONE
        g[2][i]=TREES.get(q,0)
    return g


def flood(g,p,start,omit=frozenset()):
    def allowed(q,d):
        return q in ALL and q not in omit and not any(l[at(q)] and p[l[at(q)]]&d for l in g)
    if not allowed(start,15):
        return {}
    got={start:0}
    todo=deque((start,))
    while todo:
        a=todo.popleft()
        for dx,dy,d,e in cabo.DIR:
            b=a[0]+dx,a[1]+dy
            if b not in got and allowed(a,d) and allowed(b,e):
                got[b]=got[a]+1
                todo.append(b)
    return got


def verify(g,r):
    cabo.need(len(g)==3 and all(len(l)==W*H for l in g),"bad limestone apron layers")
    low,mid,top=g
    p={int(k):v for k,v in r["passage"].items()}
    z={int(k):v for k,v in r["priority"].items()}
    cabo.need(r["palette_id"]==1 and r["table_sha256"]==cabo.TABLE_HASHES
              and all(t in GRASS+art.DIRT and p.get(t)==z.get(t)==0 for t in low)
              and all(t in (0,STONE,CAP) for t in mid) and p.get(STONE)==p.get(CAP)==15
              and all(t==0 or t in set(TREES.values()) and p.get(t)==15 for t in top),
              "not authenticated Kanto Outside colors and collision")
    cabo.need({q for q in ALL if mid[at(q)]==CAP}==SEALED,"opened station side or main mouth")
    cabo.need(all(mid[at(q)]==STONE for q in (FACE-ARCH_BLOCK)|ROCKS),
              "main rock lip or cliff shoulder was opened")
    cabo.need({q for q in ALL if low[at(q)] in art.DIRT}==GRAVEL|ARCH_LIP,
              "changed the direct gravel apron")
    cabo.need({q for q in ALL if top[at(q)]}==set(TREES) and
              all(mid[at(q)]==STONE and top[at(q)]==tile for q,tile in TREES.items()),
              "walkable obstruction marked as a tree")
    start,end=MARKS["station_facing_side"],MARKS["closed_mouth_front"]
    d=flood(g,p,start)
    actual={q for q in ALL if all(not l[at(q)] or p[l[at(q)]]==0 for l in g)}
    cabo.need(set(d)==actual==DRY and not any(x in (0,W-1) or y in (0,H-1) for x,y in d),
              "unconfirmed cave route or disconnected dry curb")
    cabo.need(tuple(d[q] for q in MARKS.values())==EXPECTED and
              all(flood(g,p,q).get(start)==d[q] for q in MARKS.values()),"wrong route around the main mouth")
    cabo.need(end not in flood(g,p,start,BOX((26,32,15,15))),"cave approach has a side bypass")
    return d


def previous(old):
    cabo.need(old["geometry_sha256"]==STATION_SHA and old["sealed_caps"]==2 and
              not any(old[k] for k in ("transfers","paired_seam","cave_or_tunnel","door_open","installed")),
              "prior outdoor station no longer exact and detached")
    reg=cabo.json_read(cabo.HERE/"extended_registry.json")
    ids=cabo.validate(reg)
    c=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
    key="paldea:sv:research_station_4"
    row=reg["maps"].get(key,{})
    cabo.need(c["owner"]=="paldea" and ids.get(8055)==key and
              (row.get("owner"),row.get("state"),row.get("evidence"))==("paldea","reserved",cabo.PLAN)
              and [v for v in c["maps"] if v["id"]==8055 or v["key"]==key]==[
                  {"id":8055,"key":key,"name":"Estação de pesquisa 4","source_code":"named_area","state":"reference_only"}],
              "Station 4 reference changed")


def pack_and_prove():
    _, old=station.pack_and_prove()
    previous(old)
    g=geometry()
    blob=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(blob).attrs
    t=cabo.table(m["@data"],3,W,H,3)
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and t==tuple(v for l in g for v in l),"incorrect RXDATA / game elements in detached map")
    d=verify([t[i*W*H:(i+1)*W*H] for i in range(3)],station.prior.trail.landing.gate.receipt())
    return blob,{"size":[W,H],"dry_cells":len(d),"geometry_sha256":cabo.sha(blob),
                 "upstream_station_3_sha256":STATION_SHA,"closed_faces":len(CAPS),
                 "closed_mouth_mask_tiles":len(ARCH_BLOCK),"rock_lip_tiles":len(ARCH_LIP),
                 "gravel_walkable_tiles":len(GRAVEL&DRY),
                 "steps_from_station_side":{name:d[q] for name,q in MARKS.items()},
                 "reference_only":[8054,8055],"paired_station_seam":False,"cavern_interior":False,
                 "optional_cave":False,"events":0,"actors":0,"station_4_built":False,
                 "map_allocations":0,"transfers":0,"locks_changed":0,"installed":False}


def schematic():
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="730" height="520">',
       '<rect width="730" height="520" fill="#223238"/>',
       '<text x="16" y="24" fill="#fff" font-size="16" font-family="sans-serif">PALDEA | Sealed main cavern approach</text>']
    for x,y in sorted(ALL,key=lambda q:(q[1],q[0])):
        q=x,y
        c=("#282730" if q in ARCH_BLOCK else "#b78e68" if q in ARCH_LIP else "#d39058" if q in SEALED else
           "#404d58" if q in FACE else "#3c644a" if q in TREES else
           "#b9a882" if q in GRAVEL and q in DRY else "#84a56d" if q in DRY else "#546167")
        s.append(f'<rect x="{16+12*x}" y="{38+12*y}" width="12" height="12" fill="{c}"/>')
    for name,(x,y) in MARKS.items():
        s.append(f'<circle cx="{22+12*x}" cy="{44+12*y}" r="4" fill="white"><title>{name}</title></circle>')
    s.extend(['<text x="16" y="512" fill="#ebefda" font-size="13" font-family="sans-serif">'
              'Dark: solid mouth mask | Sand: approach | Orange: sealed upper-side placeholder | No travel</text>','</svg>'])
    return "\n".join(s)+"\n"


class Mouth(unittest.TestCase):
    def mutate(self,l,q,v,err):
        g=geometry()
        g[l][at(q)]=v
        with self.assertRaisesRegex(ValueError,err):
            verify(g,station.prior.trail.landing.gate.receipt())

    def test_real_map_and_straight_outdoor_graph(self):
        a=pack_and_prove()
        self.assertEqual(a,pack_and_prove())
        self.assertEqual((a[1]["dry_cells"],a[1]["steps_from_station_side"]["closed_mouth_front"]),(367,22))
        self.assertFalse(a[1]["cavern_interior"])

    def test_two_ends_remain_solid(self):
        self.mutate(1,(29,13),0,"opened station side")
        self.mutate(1,(29,37),0,"opened station side")

    def test_no_side_tunnel_or_accessible_hidden_component(self):
        self.mutate(1,(47,15),0,"main rock lip")
        self.mutate(1,(47,30),0,"unconfirmed cave route")

    def test_lip_does_not_become_a_fake_path(self):
        self.mutate(0,(29,16),GRASS[0],"gravel apron")
        self.mutate(0,(29,16),96,"not authenticated")

    def test_trees_remain_solid(self):
        self.mutate(1,(41,24),0,"obstruction")
        self.mutate(2,(41,24),0,"obstruction")

    def test_old_station_exact_no_open_gate(self):
        _, old=station.pack_and_prove()
        previous(old)
        with self.assertRaisesRegex(ValueError,"prior outdoor station"):
            previous(old|{"cave_or_tunnel":True})

    def test_schematic_not_gameplay_or_media(self):
        d=schematic()
        self.assertNotIn("<image",d)
        self.assertIn("No travel",d)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,help="new directory for detached artifacts")
    a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Mouth))
    if not r.wasSuccessful() or r.testsRun!=7:
        raise SystemExit(1)
    blob,stats=pack_and_prove()
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/"Area-Zero-Main-Cavern-Mouth-QA.rxdata").write_bytes(blob)
        (a.out/"Area-Zero-Main-Cavern-Mouth-Collision.svg").write_text(schematic(),encoding="utf-8")
        (a.out/"receipt.json").write_text(json.dumps(stats,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13X_MAIN_CAVERN_CLOSED_MOUTH_OK "+json.dumps(stats,sort_keys=True))
