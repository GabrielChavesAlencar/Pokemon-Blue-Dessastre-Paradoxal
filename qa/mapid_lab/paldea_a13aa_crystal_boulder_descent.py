"""A13aa: detached Kanto terrain for the intervening boulder and crystal descent."""
from collections import deque
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13z_station_four_approach as lower

upper,cabo,art,box=lower.earlier,lower.cabo,lower.art,lower.box
W,H=62,48
LOWER_SHA="ff6b8744fa4ae4c33675cd7ebc3aa81a99a614b2b24508d9fd5dfb68a16fd4df"
ALL=box((0,W-1,0,H-1))
SLOPE=box((17,23,33,46))|box((11,31,19,37))|box((24,36,19,24))
GALLERY=box((30,48,14,22))|box((43,55,9,20))
TUNNEL=box((49,55,1,12))
BOULDER=box((17,24,25,32))
PILLAR=box((37,42,14,17))
GEM=box((41,43,18,20))
OBJECTS=BOULDER|PILLAR|GEM
DRY=(SLOPE|GALLERY|TUNNEL)-OBJECTS
CAPS=box((19,21,47,47))|box((51,53,0,0))
LEFT=box((11,16,28,28))
RIGHT=box((25,31,28,28))
NECK=box((49,55,6,6))
MARKS={
    "arrival":(20,46),"boulder_left":(15,29),"boulder_right":(27,29),"lower_bend":(28,21),
    "gem_beside_pillar":(44,18),"tunnel_entry":(52,10),"tunnel_closed_end":(52,1),
}
STEPS=(0,22,24,33,52,68,77)


def index(q):
    return q[0]+W*q[1]


def geometry():
    cabo.need(not DRY&(CAPS|OBJECTS) and not GEM&PILLAR
              and all((x,17) in PILLAR for x in (41,42)),"invalid gem contact or sealed limit")
    floor,wall,detail=[[0]*(W*H) for _ in range(3)]
    for q in ALL:
        x,y=q
        i=index(q)
        tx=art.STREET if q in GALLERY else art.DIRT
        floor[i]=tx[(x+2*y+x*y)%len(tx)]
        wall[i]=art.CAP if q in CAPS else 0 if q in DRY else art.STONE
        detail[i]=art.STONE if q in OBJECTS else 0
    return floor,wall,detail


def verify(g,r):
    low,mid,top=g
    p={int(k):v for k,v in r["passage"].items()}
    z={int(k):v for k,v in r["priority"].items()}
    cabo.need(r["palette_id"]==1 and r["table_sha256"]==cabo.TABLE_HASHES
              and all(len(plane)==W*H for plane in g)
              and all(t in art.DIRT+art.STREET and p[t]==z[t]==0 for t in low)
              and all(t in (0,art.STONE,art.CAP) for t in mid)
              and all(t in (0,art.STONE) for t in top)
              and p[art.STONE]==p[art.CAP]==15 and z[art.STONE]==z[art.CAP]==0,"unverified Kanto tiles")
    cabo.need({q for q in ALL if mid[index(q)]==art.CAP}==CAPS,"opened a sealed end")
    cabo.need({q for q in ALL if top[index(q)]}==OBJECTS and all(mid[index(q)]==art.STONE for q in OBJECTS),
              "moved or opened the boulder, pillar or gem")

    def allows(q,bit):
        return q in ALL and not any(plane[index(q)] and p[plane[index(q)]]&bit for plane in g)

    def walk(source,blocked=frozenset()):
        if source in blocked or not allows(source,15):
            return {}
        d={source:0}
        todo=deque((source,))
        while todo:
            a=todo.popleft()
            for dx,dy,bit,back in cabo.DIR:
                b=a[0]+dx,a[1]+dy
                if b not in d and b not in blocked and allows(a,bit) and allows(b,back):
                    d[b]=d[a]+1
                    todo.append(b)
        return d

    actual={q for q in ALL if allows(q,15)}
    a,b=MARKS["arrival"],MARKS["tunnel_closed_end"]
    d=walk(a)
    cabo.need(set(d)==actual==DRY and all(0<x<W-1 and 0<y<H-1 for x,y in actual),
              "disconnected path or unproved shortcut")
    cabo.need(tuple(d[q] for q in MARKS.values())==STEPS
              and all(walk(q).get(a)==d[q] for q in MARKS.values()),"incorrect route sequence")
    via_right,via_left=walk(a,LEFT),walk(a,RIGHT)
    cabo.need(via_right.get(b)==77 and via_left.get(b)==85
              and walk(b,LEFT).get(a)==77 and walk(b,RIGHT).get(a)==85
              and b not in walk(a,LEFT|RIGHT) and b not in walk(a,NECK),
              "expected two boulder lanes and one tunnel neck")
    return d,via_left[b],via_right[b]


def save_map(builder):
    return cabo.pack({"width":builder.W,"height":builder.H},1,builder.geometry())


def build():
    y,z=(cabo.sha(save_map(b)) for b in (upper,lower))
    cabo.need(y==lower.PRIOR_SHA and z==LOWER_SHA and upper.DRY.isdisjoint(upper.SEALED)
              and lower.DRY.isdisjoint(lower.CAPS),"previous isolated geometry changed")
    upper.upstream()
    g=geometry()
    b=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(b).attrs
    t=cabo.table(m["@data"],3,W,H,3)
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and t==tuple(v for l in g for v in l)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs")),
              "not detached RXDATA")
    d,lane_l,lane_r=verify([t[i*W*H:(i+1)*W*H] for i in range(3)],upper.palette())
    return b,{"size":[W,H],"dry_cells":len(d),"boulder_tiles":len(BOULDER),"pillar_tiles":len(PILLAR),
              "gem_proxy_tiles":len(GEM),"left_lane_steps":lane_l,"right_lane_steps":lane_r,
              "steps_from_arrival":{k:d[q] for k,q in MARKS.items()},"sealed_caps":2,
              "geometry_sha256":cabo.sha(b),"A13y_unchanged":y,"A13z_unchanged":z,"connections":0,
              "station_4_reference_only":8055,"events":0,"map_allocations":0,"seam_alignment_claimed":False,
              "installed":False}


def diagram():
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="660" height="540">',
       '<rect width="660" height="540" fill="#263040"/>',
       '<text x="16" y="25" fill="#fff" font-family="sans-serif" font-size="15">PALDEA | Descida da rocha e galeria da gema</text>']
    for x,y in sorted(ALL,key=lambda p:(p[1],p[0])):
        q=x,y
        c="#ca8248" if q in CAPS else "#819bcb" if q in GEM else "#85848b" if q in OBJECTS else (
            "#aab5bf" if q in GALLERY and q in DRY else "#b9a581" if q in DRY else "#435161")
        s.append(f'<rect x="{16+10*x}" y="{34+10*y}" width="10" height="10" fill="{c}"/>')
    for k,(x,y) in MARKS.items():
        s.append(f'<circle cx="{21+10*x}" cy="{39+10*y}" r="3" fill="white"><title>{k}</title></circle>')
    s.extend(['<text x="16" y="531" fill="white" font-family="sans-serif" font-size="12">'
              'Laranja: limites fechados | Azul: gema representada por rocha sólida | Sem viagem</text>','</svg>'])
    return "\n".join(s)+"\n"


class BoulderDescent(unittest.TestCase):
    def mutate(self,layer,q,v,msg):
        g=geometry()
        g[layer][index(q)]=v
        with self.assertRaisesRegex(ValueError,msg):
            verify(g,upper.palette())

    def test_two_distinct_boulder_lanes_in_both_directions(self):
        b,r=build()
        self.assertEqual((b,r),build())
        self.assertEqual((r["dry_cells"],r["left_lane_steps"],r["right_lane_steps"]),(708,85,77))

    def test_entry_and_tunnel_end_stay_sealed(self):
        for q in ((20,47),(52,0)):
            self.mutate(1,q,0,"opened a sealed end")

    def test_boulder_cannot_be_walked_over(self):
        self.mutate(1,(19,28),0,"opened the boulder")
        self.mutate(2,(19,28),0,"moved or opened")

    def test_crystal_near_pillar_is_solid_and_inert(self):
        self.mutate(1,(43,18),0,"moved or opened")
        self.mutate(1,(39,15),0,"moved or opened")

    def test_no_cave_wall_shortcut_or_tunnel_attachment(self):
        self.mutate(1,(48,6),0,"unproved shortcut")
        self.mutate(1,(52,6),art.STONE,"unproved shortcut")

    def test_refuses_unverified_tile(self):
        self.mutate(0,(20,46),1205,"unverified Kanto tiles")

    def test_prev_maps_and_registry_and_diagram_stay_isolated(self):
        _,r=build()
        self.assertEqual((r["A13y_unchanged"],r["A13z_unchanged"]),(lower.PRIOR_SHA,LOWER_SHA))
        self.assertEqual((r["connections"],r["map_allocations"],r["station_4_reference_only"]),(0,0,8055))
        self.assertFalse(r["seam_alignment_claimed"])
        self.assertNotIn("<image",diagram())


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(BoulderDescent))
    if not r.wasSuccessful() or r.testsRun!=7:
        raise SystemExit(1)
    b,receipt=build()
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/"Area-Zero-Boulder-Crystal-Descent-QA.rxdata").write_bytes(b)
        (a.out/"Area-Zero-Boulder-Crystal-Descent-Collision.svg").write_text(diagram(),encoding="utf-8")
        (a.out/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13AA_CRYSTAL_BOULDER_DESCENT_OK "+json.dumps(receipt,sort_keys=True))
