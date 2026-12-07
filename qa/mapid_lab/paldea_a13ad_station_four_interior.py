"""A13ad: detached original 2D Kanto study of the damaged Station 4 interior."""
from collections import deque
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13s_station_one_interior as clean
import paldea_a13z_station_four_approach as exterior

cabo,indoor,BOX=clean.cabo,clean.indoor,clean.BOX
W,H=36,26
FLOOR,WALL=clean.FLOOR,clean.WALL
EXTERIOR_SHA="ff6b8744fa4ae4c33675cd7ebc3aa81a99a614b2b24508d9fd5dfb68a16fd4df"
STATION1_SHA="a8acaec42de3d69ec7f316c0f06d89e11f01c2ef9810fed66118697bd0dca967"
ALL=BOX((0,W-1,0,H-1))
ROOM=BOX((4,31,7,21))|BOX((10,25,4,22))|BOX((7,9,6,8))|BOX((26,28,6,8))|BOX((7,28,22,22))|BOX((14,21,22,24))|BOX((3,32,10,18))
RAILS=BOX((10,25,4,4))|BOX((10,10,5,12))|BOX((25,25,5,12))|BOX((10,15,12,12))|BOX((20,25,12,12))
STEP=BOX((16,19,12,12))
PLATFORM=BOX((13,22,5,11))|BOX((11,24,7,10))
MARK={(16,8),(17,7),(18,7),(19,7),(20,8),(20,9),(19,10),(18,10),(17,10),(16,9)}
SHUTTER=BOX((16,19,25,25))
PROPS={
    "rear_console":((16,5),((451,452,453,454),(459,460,461,462))),
    "left_cylinders":((7,6),((451,452,453),(459,460,461))),
    "right_cylinders":((26,6),((452,453,454),(460,461,462))),
    "inert_rest_bench":((25,16),((536,537,538,525,526),)),
}
FURNITURE={(x+i,y+j):v for ((x,y),rows) in PROPS.values() for j,row in enumerate(rows) for i,v in enumerate(row)}
CRYSTALS=BOX((5,7,11,15))|BOX((26,28,9,12))|BOX((22,23,8,9))
WALLS=ALL-ROOM|RAILS
DRY=ROOM-RAILS-FURNITURE.keys()-CRYSTALS
MARKS={"inside_sealed_shutter":(18,24),"lower_hall":(18,13),"faceted_dais":(18,10),"rear_console_front":(18,7),
       "left_cylinders_front":(8,8),"right_cylinders_front":(27,8),"rest_footprint_front":(27,17),
       "left_crystal_margin":(8,13),"right_crystal_margin":(24,10),"dais_crystal_margin":(21,10)}
STEPS=(0,11,14,17,26,29,16,21,20,17)


def index(q):
    return q[0]+W*q[1]


def geometry():
    cabo.need(SHUTTER<=WALLS and (MARK|STEP)<=DRY
              and (CRYSTALS|FURNITURE.keys())<=ROOM-RAILS
              and not CRYSTALS&FURNITURE.keys() and bool(CRYSTALS&PLATFORM),"invalid damaged room")
    floor,mid,high=[[0]*(W*H) for _ in range(3)]
    for q in ALL:
        x,y=q
        i=index(q)
        floor[i]=395 if q in MARK else 398 if q in PLATFORM else FLOOR[(x+3*y+x*y)%len(FLOOR)]
        mid[i]=WALL if q in WALLS else FURNITURE.get(q,0)
        if q in CRYSTALS:
            mid[i]=525 if (x+y)%2 else 526
        high[i]=391 if q in STEP else 0
    return floor,mid,high


def verify(g,r):
    low,mid,high=g
    p={int(k):v for k,v in r["passage"].items()}
    z={int(k):v for k,v in r["priority"].items()}
    cabo.need(all(len(l)==W*H for l in g)
              and r["anchor_name"]=="Pewter Museum" and r["anchor_map"]=="Data/Map029.rxdata"
              and r["table_sha256"]==indoor.TABLES and r["proof"]["palette_id"]==indoor.SLOT
              and r["proof"]["palette_art_sha256"]==indoor.ART_SHA
              and all(t in FLOOR and p[t]==z[t]==0 for t in low)
              and all(t==0 or p.get(t)==15 and z.get(t)==0 for t in mid)
              and all(t in (0,391) for t in high) and p[391]==0 and z[391]==1,"unverified Kanto Museum tiles")
    cabo.need(all(mid[index(q)]==WALL for q in SHUTTER),"sealed shutter opening")
    cabo.need({q for q in ALL if mid[index(q)]==WALL}==WALLS,"wall or dais rail opened")
    cabo.need(all(mid[index(q)]==t for q,t in FURNITURE.items())
              and all(mid[index(q)]==(525 if sum(q)%2 else 526) for q in CRYSTALS)
              and {q for q in ALL if mid[index(q)] not in (0,WALL)}==CRYSTALS|FURNITURE.keys(),
              "equipment or crystal proxy changed")
    cabo.need({q for q in ALL if high[index(q)]==391}==STEP and
              all(low[index(q)]==395 and mid[index(q)]==high[index(q)]==0 for q in MARK),
              "dais approach or inert emblem changed")

    def allowed(q,bit=15):
        return q in ALL and all(not layer[index(q)] or not p[layer[index(q)]]&bit for layer in g)

    def flood(source,omit=frozenset()):
        if not allowed(source) or source in omit:
            return {}
        seen={source:0}
        todo=deque((source,))
        while todo:
            a=todo.popleft()
            for dx,dy,out,back in cabo.DIR:
                b=a[0]+dx,a[1]+dy
                if b not in seen and b not in omit and allowed(a,out) and allowed(b,back):
                    seen[b]=seen[a]+1
                    todo.append(b)
        return seen

    start=MARKS["inside_sealed_shutter"]
    d=flood(start)
    cabo.need(set(d)==DRY=={q for q in ALL if allowed(q)} and not set(d)&SHUTTER,
              "stray room component or bypass")
    cabo.need(tuple(d[q] for q in MARKS.values())==STEPS and all(flood(q).get(start)==d[q] for q in MARKS.values()),
              "wrong landmark approach")
    cut=flood(start,STEP)
    cabo.need(MARKS["rear_console_front"] not in cut and MARKS["rest_footprint_front"] in cut,
              "dais bypass or rest footprint blocked")
    return d


def pack(layer_builder,slot):
    return cabo.pack({"width":layer_builder.W,"height":layer_builder.H},slot,layer_builder.geometry())


def build():
    old,proof=exterior.artifact()
    cabo.need(proof["geometry_sha256"]==cabo.sha(old)==EXTERIOR_SHA
              and proof["station_4_reference_only"]==8055 and proof["interior"] is False
              and proof["connections"]==proof["map_allocations"]==0 and len(exterior.SHUTTER)==4
              and cabo.sha(pack(clean,indoor.SLOT))==STATION1_SHA,"changed existing exterior or Station 1")
    g=geometry()
    b=cabo.pack({"width":W,"height":H},indoor.SLOT,g)
    m=cabo.loads(b).attrs
    t=cabo.table(m["@data"],3,W,H,3)
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,indoor.SLOT)
              and t==tuple(v for l in g for v in l) and
              not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs")),
              "not detached interior RXDATA")
    d=verify([t[i*W*H:(i+1)*W*H] for i in range(3)],clean.receipt())
    return b,{"size":[W,H],"palette_slot":indoor.SLOT,"anchor":"Pewter Museum","dry_cells":len(d),
              "sealed_shutters":1,"shutter_tiles":len(SHUTTER),"static_props":len(PROPS),"crystal_proxy_tiles":len(CRYSTALS),
              "floor_emblem_tiles":len(MARK),"dais_step_width":len(STEP),"steps_from_inside_shutter":{k:d[q] for k,q in MARKS.items()},
              "geometry_sha256":cabo.sha(b),"A13z_exterior_unchanged":EXTERIOR_SHA,"A13s_station_1_unchanged":STATION1_SHA,
              "exterior_reference_only":8055,"interior_id":None,"paired_shutter":False,"console_operational":False,
              "rest_operational":False,"teleporter_operational":False,"events":0,"actors":0,"allocations":0,
              "connections":0,"installed":False}


def diagram():
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="610" height="489">',
       '<rect width="610" height="489" fill="#29323b"/>',
       '<text x="15" y="25" fill="white" font-family="sans-serif" font-size="15">PALDEA | Interior danificado da Estação 4 (QA)</text>']
    for x,y in sorted(ALL,key=lambda q:(q[1],q[0])):
        q=x,y
        c="#c77d51" if q in SHUTTER else "#5661a7" if q in CRYSTALS else "#62768a" if q in FURNITURE else (
            "#48515c" if q in WALLS else "#7fa9a5" if q in MARK else "#98a9b3" if q in PLATFORM else "#bfcace")
        s.append(f'<rect x="{15+16*x}" y="{34+16*y}" width="16" height="16" fill="{c}"/>')
    for k,(x,y) in MARKS.items():
        s.append(f'<circle cx="{23+16*x}" cy="{42+16*y}" r="4" fill="white"><title>{k}</title></circle>')
    s.extend(['<text x="15" y="476" fill="white" font-family="sans-serif" font-size="12">'
              'Laranja: vedação | Violeta: cristal inerte | Sem interação ou instalação</text>','</svg>'])
    return "\n".join(s)+"\n"


class StationFourRoom(unittest.TestCase):
    def change(self,l,q,v,error):
        g=geometry()
        g[l][index(q)]=v
        with self.assertRaisesRegex(ValueError,error):
            verify(g,clean.receipt())

    def test_reproducible_and_reachable_room(self):
        b,r=build()
        self.assertEqual((b,r),build())
        self.assertEqual((r["dry_cells"],r["steps_from_inside_shutter"]["rear_console_front"]),(432,17))

    def test_sealed_door(self):
        for p in ((16,25),(19,25)):
            self.change(1,p,0,"sealed shutter")

    def test_damaged_props_and_crystals_are_solid(self):
        for p in ((18,6),(6,13),(27,10),(22,9),(27,16)):
            self.change(1,p,0,"equipment or crystal")

    def test_dais_requires_approach_and_mark_is_inert(self):
        self.change(1,(25,9),0,"rail opened")
        self.change(2,(18,12),0,"dais approach")
        self.change(0,(18,10),398,"inert emblem")

    def test_reject_unproved_palette_anchor(self):
        with self.assertRaisesRegex(ValueError,"unverified Kanto Museum"):
            verify(geometry(),clean.receipt()|{"anchor_map":"Data/Map8055.rxdata"})

    def test_previous_public_refs_and_hashes_unchanged(self):
        _,r=build()
        self.assertEqual((r["A13z_exterior_unchanged"],r["A13s_station_1_unchanged"]),(EXTERIOR_SHA,STATION1_SHA))
        self.assertIsNone(r["interior_id"])
        self.assertFalse(r["paired_shutter"])

    def test_no_active_features_or_external_media(self):
        _,r=build()
        self.assertTrue(all(r[k] is False for k in ("console_operational","rest_operational","teleporter_operational","installed")))
        self.assertNotIn("<image",diagram())


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path)
    a=cli.parse_args()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(StationFourRoom))
    if not result.wasSuccessful() or result.testsRun!=7:
        raise SystemExit(1)
    b,r=build()
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/"Research-Station-4-Interior-QA.rxdata").write_bytes(b)
        (a.out/"Research-Station-4-Interior-Collision.svg").write_text(diagram(),encoding="utf-8")
        (a.out/"receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13AD_STATION_FOUR_INTERIOR_OK "+json.dumps(r,sort_keys=True))
