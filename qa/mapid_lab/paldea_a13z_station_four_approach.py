"""A13z: detached final tunnel apron and Station 4 exterior in the main cavern."""
from collections import deque
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13y_first_cavern_room as earlier

cabo,art,box=earlier.cabo,earlier.art,earlier.BOX
W,H=66,45
PRIOR_SHA="e5ef767aeb507f88bebd96495b88b6d58be676b6269f97ae7425e92249314f23"
ALL=box((0,W-1,0,H-1))
TUNNEL=box((8,12,30,43))|box((8,19,28,32))
CHAMBER=box((16,49,23,37))|box((23,53,17,26))
PORCH=box((33,36,14,18))
PIERS=box((19,24,26,29))|box((40,45,28,32))|box((24,28,18,21))
# Retain the series' modular station frontage, but not an imported image or another station's layout.
SHELL=box((28,42,8,13))|box((30,40,6,7))
SHUTTER=box((33,36,13,13))
ENTRY=box((9,11,44,44))
CAPS=SHUTTER|ENTRY
DRY=(TUNNEL|CHAMBER|PORCH)-PIERS
MARKS={"inside_terminal_tunnel":(10,43),"tunnel_neck":(10,34),"chamber_mouth":(16,30),
       "chamber_floor":(30,32),"beside_rock":(44,23),"porch":(35,16),"before_closed_shutter":(35,14)}
EXPECTED=(0,9,19,31,54,52,54)
FACADE=(1968,1969,1970,1971,1972)


def index(q):
    return q[0]+W*q[1]


def geometry():
    cabo.need(not DRY&(PIERS|CAPS|SHELL) and SHUTTER<=SHELL,"bad station footprint")
    floor,wall,detail=[[0]*(W*H) for _ in range(3)]
    for q in ALL:
        x,y=q
        i=index(q)
        texture=art.STREET if q in PORCH else art.DIRT
        floor[i]=texture[(x+3*y+x*y)%len(texture)]
        wall[i]=art.CAP if q in CAPS else 0 if q in DRY else art.STONE
        detail[i]=FACADE[(x+y)%len(FACADE)] if q in SHELL-SHUTTER else art.STONE if q in PIERS else 0
    return floor,wall,detail


def check(g,receipt):
    p={int(k):v for k,v in receipt["passage"].items()}
    z={int(k):v for k,v in receipt["priority"].items()}
    low,mid,high=g
    cabo.need(receipt["palette_id"]==1 and receipt["table_sha256"]==cabo.TABLE_HASHES
              and all(len(l)==W*H for l in g)
              and all(t in art.DIRT+art.STREET and p[t]==z[t]==0 for t in low)
              and all(t in (0,art.CAP,art.STONE) for t in mid)
              and all(t in (0,art.STONE)+FACADE for t in high)
              and all(p[t]==15 and z[t]==0 for t in FACADE+(art.STONE,art.CAP)),
              "unverified Kanto tiles")
    cabo.need({q for q in ALL if mid[index(q)]==art.CAP}==CAPS,"opened shutter or tunnel cap")
    cabo.need(all(mid[index(q)]==art.STONE and high[index(q)]==art.STONE for q in PIERS)
              and {q for q in ALL if high[index(q)] in FACADE}==SHELL-SHUTTER,
              "opened a solid rock or changed facade")

    def allowed(q,bit):
        return q in ALL and all(not l[index(q)] or not p[l[index(q)]]&bit for l in g)

    def walk(start,omit=frozenset()):
        if start in omit or not allowed(start,15):
            return {}
        d={start:0}
        queue=deque((start,))
        while queue:
            a=queue.popleft()
            for dx,dy,out,back in cabo.DIR:
                b=a[0]+dx,a[1]+dy
                if b not in d and b not in omit and allowed(a,out) and allowed(b,back):
                    d[b]=d[a]+1
                    queue.append(b)
        return d

    actual={q for q in ALL if allowed(q,15)}
    source,end=MARKS["inside_terminal_tunnel"],MARKS["before_closed_shutter"]
    d=walk(source)
    cabo.need(set(d)==actual==DRY and all(0<x<W-1 and 0<y<H-1 for x,y in actual),
              "walkable outside or disconnected gallery")
    cabo.need(tuple(d[q] for q in MARKS.values())==EXPECTED and
              all(walk(q).get(source)==d[q] for q in MARKS.values()),"station approach changed")
    for cut in (box((8,12,40,40)),box((33,36,15,15))):
        cabo.need(end not in walk(source,cut),"short circuit around tunnel or porch")
    cabo.need(not any(walk(q) for q in CAPS),"cap accepted a traversal")
    return d


def prior_digest():
    b=cabo.pack({"width":earlier.W,"height":earlier.H},1,earlier.geometry())
    digest=cabo.sha(b)
    cabo.need(digest==PRIOR_SHA and earlier.DRY.isdisjoint(earlier.SEALED),"A13y preimage changed")
    return digest


def artifact():
    # A13y upstream also verifies that the A13x geometry is unchanged and 8055 is still only a reference.
    older=earlier.upstream()
    g=geometry()
    b=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(b).attrs
    t=cabo.table(m["@data"],3,W,H,3)
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and t==tuple(v for l in g for v in l) and
              not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs")),
              "not detached RXDATA")
    d=check([t[i*W*H:(i+1)*W*H] for i in range(3)],earlier.palette())
    return b,{"size":[W,H],"dry_cells":len(d),"solid_rock_tiles":len(PIERS),"facade_tiles":len(SHELL-SHUTTER),
              "station_4_reference_only":8055,"sealed_caps":2,"shutter_cells":len(SHUTTER),"events":0,
              "previous_A13y_sha256":prior_digest(),"previous_A13x_sha256":older,
              "geometry_sha256":cabo.sha(b),"steps_from_tunnel":{k:d[q] for k,q in MARKS.items()},
              "connections":0,"map_allocations":0,"interior":False,"installed":False,
              "intervening_route_and_seam_proven":False}


def diagram():
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="690" height="512">',
       '<rect width="690" height="512" fill="#262e3c"/>',
       '<text x="15" y="24" fill="white" font-family="sans-serif" font-size="15">PALDEA | A13z: aproximação selada da Estação 4</text>']
    for x,y in sorted(ALL,key=lambda q:(q[1],q[0])):
        q=x,y
        c="#b87346" if q in CAPS else "#72828e" if q in SHELL else "#8580a6" if q in PIERS else (
            "#dcc39b" if q in PORCH else "#b6a07f" if q in TUNNEL else "#acabc0" if q in DRY else "#3e4b5e")
        s.append(f'<rect x="{15+10*x}" y="{37+10*y}" width="10" height="10" fill="{c}"/>')
    for label,(x,y) in MARKS.items():
        s.append(f'<circle cx="{20+10*x}" cy="{42+10*y}" r="3" fill="#fff"><title>{label}</title></circle>')
    s.extend(['<text x="15" y="506" fill="#fff" font-family="sans-serif" font-size="12">'
              'Laranja: caps sólidos | Violeta: rocha sólida | Sem viagem ou instalação</text>','</svg>'])
    return "\n".join(s)+"\n"


class StationFourApproach(unittest.TestCase):
    def change(self,layer,q,v,error):
        g=geometry()
        g[layer][index(q)]=v
        with self.assertRaisesRegex(ValueError,error):
            check(g,earlier.palette())

    def test_two_way_reachable_shutter_and_repeatable_bytes(self):
        b,r=artifact()
        self.assertEqual((b,r),artifact())
        self.assertEqual((r["dry_cells"],r["steps_from_tunnel"]["before_closed_shutter"]),(745,54))

    def test_caps_stay_closed(self):
        for q in ((10,44),(35,13)):
            self.change(1,q,0,"opened shutter or tunnel cap")

    def test_rocks_and_facade_are_solid(self):
        self.change(1,(20,27),0,"solid rock")
        self.change(2,(39,10),0,"changed facade")

    def test_no_cave_wall_shortcut_or_disconnected_patch(self):
        self.change(1,(60,26),0,"walkable outside")
        self.change(1,(8,42),art.STONE,"walkable outside")

    def test_refuse_uncertified_palette(self):
        self.change(0,(10,34),1205,"unverified Kanto tiles")

    def test_previous_maps_and_station_reservation_still_detached(self):
        _,r=artifact()
        self.assertEqual(r["previous_A13y_sha256"],PRIOR_SHA)
        self.assertEqual(r["previous_A13x_sha256"],earlier.OUTSIDE_SHA)
        self.assertEqual((r["station_4_reference_only"],r["connections"],r["events"]),(8055,0,0))
        self.assertFalse(r["intervening_route_and_seam_proven"])
        self.assertFalse(r["installed"])

    def test_schematic_has_no_original_media(self):
        self.assertIn("Sem viagem",diagram())
        self.assertNotIn("<image",diagram())


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(StationFourApproach))
    if not r.wasSuccessful() or r.testsRun!=7:
        raise SystemExit(1)
    b,receipt=artifact()
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/"Area-Zero-Station-4-Approach-QA.rxdata").write_bytes(b)
        (a.out/"Area-Zero-Station-4-Approach-Collision.svg").write_text(diagram(),encoding="utf-8")
        (a.out/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13Z_STATION_FOUR_APPROACH_OK "+json.dumps(receipt,sort_keys=True))
