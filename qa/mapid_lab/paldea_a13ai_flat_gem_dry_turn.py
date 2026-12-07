"""A13ai: detached lower hollow, flat gem proxy, and dry right turn only."""
from collections import deque
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13ah_fenced_round_gallery as upper

cabo,art,box,ellipse=upper.cabo,upper.art,upper.box,upper.ellipse
W,H=68,46
PARENT_SHA="5f3f3ba8a3fc2b73bdcf281c4dc7cfa93a470631433e53e4584a75d3051c92db"
ALL=box((0,W-1,0,H-1))
ENTRY=box((14,18,35,44))|box((14,20,29,37))
TERRACE=ellipse(31,26,20,11)
GEM=ellipse(31,22,11,5)
ROCKS=box((15,17,26,27))|box((37,40,30,32))|box((45,47,20,21))
RIGHT=box((46,55,26,30))|box((52,58,22,29))|box((56,66,21,25))
DRY=(ENTRY|TERRACE|RIGHT)-GEM-ROCKS
CAPS=box((15,17,45,45))|box((67,67,22,24))
NECK=box((62,62,21,25))
MARKS={"upper_ramp_arrival":(16,44),"open_hollow":(17,34),"gem_view":(30,29),"gem_foot":(31,28),
       "rightward_exit":(44,27),"first_right_bend":(53,25),"end_above_lower_water":(66,23)}
EXPECTED=(0,11,29,31,45,56,71)


def index(q):
    return q[0]+W*q[1]


def geometry():
    cabo.need(not DRY&(CAPS|GEM|ROCKS) and not GEM&ROCKS and bool(GEM&TERRACE),"bad flat gemstone layout")
    floor,wall,top=[[0]*(W*H) for _ in range(3)]
    for q in ALL:
        x,y=q
        i=index(q)
        tex=art.STREET if q in TERRACE or q in GEM else art.DIRT
        floor[i]=tex[(x+3*y+x*y)%len(tex)]
        wall[i]=art.CAP if q in CAPS else 0 if q in DRY else art.STONE
        top[i]=art.STONE if q in GEM else 0
    return floor,wall,top


def validate(g):
    low,mid,top=g
    r=upper.upper.palette()
    p={int(k):v for k,v in r["passage"].items()}
    z={int(k):v for k,v in r["priority"].items()}
    cabo.need(r["palette_id"]==1 and r["table_sha256"]==cabo.TABLE_HASHES
              and all(len(l)==W*H for l in g) and all(t in art.DIRT+art.STREET and p[t]==z[t]==0 for t in low)
              and all(t in (0,art.STONE,art.CAP) for t in mid) and all(t in (0,art.STONE) for t in top)
              and all(p[t]==15 and z[t]==0 for t in (art.STONE,art.CAP)),"uncertified Kanto palette")
    cabo.need({q for q in ALL if mid[index(q)]==art.CAP}==CAPS,"opened one of the sealed ends")
    cabo.need({q for q in ALL if top[index(q)]}==GEM and all(mid[index(q)]==art.STONE for q in GEM|ROCKS),
              "flat gem or rocks no longer solid")
    actual={q for q in ALL if not any(l[index(q)] and p[l[index(q)]] for l in g)}

    def walk(start,cut=frozenset()):
        if start not in actual or start in cut:
            return {}
        d={start:0}
        stack=deque((start,))
        while stack:
            x,y=stack.popleft()
            for dx,dy,_,_ in cabo.DIR:
                b=x+dx,y+dy
                if b in actual and b not in d and b not in cut:
                    d[b]=d[(x,y)]+1
                    stack.append(b)
        return d

    a,b=MARKS["upper_ramp_arrival"],MARKS["end_above_lower_water"]
    d=walk(a)
    cabo.need(set(d)==actual==DRY and all(0<x<W-1 and 0<y<H-1 for x,y in d),"unverified dry cell or cliff bypass")
    cabo.need(tuple(d[q] for q in MARKS.values())==EXPECTED and
              all(walk(q).get(a)==d[q] for q in MARKS.values()),"flat-gem landmark or return path changed")
    cut=walk(a,NECK)
    cabo.need(b not in cut and a not in walk(b,NECK) and MARKS["gem_foot"] in cut,
              "alternate exit bypasses right dry ramp")
    return d


def proof():
    b,previous=upper.build()
    cabo.need(cabo.sha(b)==previous["geometry_sha256"]==PARENT_SHA
              and previous["sealed_caps"]==2 and not previous["paired_seam"]
              and previous["zero_lab_reference_only"]==8056 and not previous["flat_gem_built"],
              "A13ah or its closed ramp changed")
    g=geometry()
    specimen=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(specimen).attrs
    t=cabo.table(m["@data"],3,W,H,3)
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and t==tuple(v for plane in g for v in plane)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs")),
              "not isolated RXDATA")
    d=validate([t[i*W*H:(i+1)*W*H] for i in range(3)])
    return specimen,{"size":[W,H],"dry_cells":len(d),"flat_gem_solid_proxy_cells":len(GEM),"sealed_caps":2,
                     "steps_from_ramp":{k:d[q] for k,q in MARKS.items()},"A13ah_unchanged":PARENT_SHA,
                     "geometry_sha256":cabo.sha(specimen),"zero_lab_reference_only":8056,"water_tiles":0,
                     "water_crossing":False,"lab_gate_built":False,"lab_gate_opened":False,"paired_seam":False,
                     "connections":0,"actors":0,"events":0,"allocated_ids":0,"teleport":False,"installed":False}


def diagram():
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="712" height="522">',
       '<rect width="712" height="522" fill="#263441"/>',
       '<text x="15" y="24" fill="white" font-family="sans-serif" font-size="15">PALDEA | Terraço seco da gema plana</text>']
    for x,y in sorted(ALL,key=lambda q:(q[1],q[0])):
        q=x,y
        c="#bf7647" if q in CAPS else "#8c99c8" if q in GEM else "#716a88" if q in ROCKS else (
            "#c5ab87" if q in RIGHT and q in DRY else "#b3b4c6" if q in DRY else "#435064")
        s.append(f'<rect x="{15+10*x}" y="{35+10*y}" width="10" height="10" fill="{c}"/>')
    for k,(x,y) in MARKS.items():
        s.append(f'<circle cx="{20+10*x}" cy="{40+10*y}" r="3" fill="white"><title>{k}</title></circle>')
    s.extend(['<text x="15" y="515" fill="white" font-family="sans-serif" font-size="12">'
              'Azul: gema sólida | Areia: trajeto seco à direita | Laranja: limites fechados</text>','</svg>'])
    return "\n".join(s)+"\n"


class FlatGemHollow(unittest.TestCase):
    def change(self,l,q,v,msg):
        g=geometry()
        g[l][index(q)]=v
        with self.assertRaisesRegex(ValueError,msg):
            validate(g)

    def test_walk_both_ways_and_repeatable_rxdata(self):
        b,r=proof()
        self.assertEqual((b,r),proof())
        self.assertEqual((r["dry_cells"],r["steps_from_ramp"]["end_above_lower_water"]),(660,71))

    def test_both_limits_sealed(self):
        for q in ((16,45),(67,23)):
            self.change(1,q,0,"sealed ends")

    def test_gem_is_not_a_jumpable_or_walkable_surface(self):
        self.change(1,(31,22),0,"gem or rocks")
        self.change(2,(31,22),0,"gem or rocks")

    def test_no_bypass_or_stepping_off_ramp(self):
        self.change(1,(62,20),0,"unverified dry cell")
        self.change(1,(62,23),art.STONE,"unverified dry cell")

    def test_wrong_palette_not_allowed(self):
        self.change(0,(16,44),1205,"uncertified Kanto palette")

    def test_no_native_or_water_or_gate(self):
        _,r=proof()
        self.assertEqual((r["zero_lab_reference_only"],r["allocated_ids"],r["connections"],r["water_tiles"]),(8056,0,0,0))
        for k in ("water_crossing","lab_gate_built","lab_gate_opened","paired_seam","installed"):
            self.assertFalse(r[k])

    def test_earlier_hash_and_no_external_media(self):
        _,r=proof()
        self.assertEqual(r["A13ah_unchanged"],PARENT_SHA)
        self.assertNotIn("<image",diagram())


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path)
    a=cli.parse_args()
    t=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(FlatGemHollow))
    if not t.wasSuccessful() or t.testsRun!=7:
        raise SystemExit(1)
    b,p=proof()
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/"Area-Zero-Flat-Gem-Dry-Turn-QA.rxdata").write_bytes(b)
        (a.out/"Area-Zero-Flat-Gem-Dry-Turn-Collision.svg").write_text(diagram(),encoding="utf-8")
        (a.out/"receipt.json").write_text(json.dumps(p,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13AI_FLAT_GEM_DRY_TURN_OK "+json.dumps(p,sort_keys=True))
