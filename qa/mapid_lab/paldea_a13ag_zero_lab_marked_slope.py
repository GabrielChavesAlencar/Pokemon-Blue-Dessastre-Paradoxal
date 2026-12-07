"""A13ag: detached post-station slope and marked-plate junction on Kanto tiles."""
from collections import deque
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13af_station_four_door_boundary as boundary

cabo,art,BOX=boundary.cabo,boundary.room.exterior.art,boundary.room.BOX
W,H=64,44
ALL=BOX((0,W-1,0,H-1))
SLOPE=BOX((30,34,31,42))|BOX((28,37,29,34))
JUNCTION=BOX((22,45,23,32))
LEFT=BOX((9,25,23,28))|BOX((8,13,13,25))|BOX((3,11,9,15))|BOX((1,5,10,13))
RIGHT_STUB=BOX((42,58,25,28))
PLATE=BOX((29,34,21,24))
ROCKS=BOX((37,40,29,30))|BOX((15,17,24,24))|BOX((8,9,15,18))
CAPS={"slope_near_station":BOX((31,33,43,43)),"lower_left":BOX((0,0,10,12)),
      "unknown_right_continuation":BOX((59,59,25,28))}
SEALED=set().union(*CAPS.values())
DRY=(SLOPE|JUNCTION|LEFT|RIGHT_STUB)-PLATE-ROCKS
MARKS={"arrival":(32,42),"lower_slope":(32,33),"marked_plate_front":(31,25),
       "left_branch":(18,26),"left_lower_bend":(11,16),"sealed_left":(1,11),
       "sealed_right_stub":(58,26)}
EXPECTED=(0,9,18,30,47,62,42)


def index(q):
    return q[0]+W*q[1]


def geometry():
    cabo.need(not DRY&(SEALED|PLATE|ROCKS) and not PLATE&ROCKS,"bad junction or overlap")
    floor,wall,decor=[[0]*(W*H) for _ in range(3)]
    for q in ALL:
        x,y=q
        i=index(q)
        tx=art.STREET if q in JUNCTION|PLATE else art.DIRT
        floor[i]=tx[(x+3*y+x*y)%len(tx)]
        wall[i]=art.CAP if q in SEALED else 0 if q in DRY else art.STONE
        # Generic Kanto stone proxy; no reproduction of the original glyph.
        decor[i]=art.STONE if q in PLATE else 0
    return floor,wall,decor


def palette():
    return boundary.room.exterior.earlier.palette()


def verify(g,r):
    low,mid,top=g
    p={int(k):v for k,v in r["passage"].items()}
    z={int(k):v for k,v in r["priority"].items()}
    cabo.need(len(g)==3 and all(len(l)==W*H for l in g)
              and r["palette_id"]==1 and r["table_sha256"]==cabo.TABLE_HASHES
              and all(t in art.DIRT+art.STREET and p[t]==z[t]==0 for t in low)
              and all(t in (0,art.STONE,art.CAP) for t in mid)
              and all(t in (0,art.STONE) for t in top)
              and p[art.STONE]==p[art.CAP]==15 and z[art.STONE]==z[art.CAP]==0,"uncertified Kanto tiles")
    cabo.need({q for q in ALL if mid[index(q)]==art.CAP}==SEALED,"opened a sealed segment end")
    cabo.need({q for q in ALL if top[index(q)]}==PLATE
              and all(mid[index(q)]==art.STONE for q in PLATE|ROCKS),"opened plate or rock")
    actual={q for q in ALL if all(not l[index(q)] or not p[l[index(q)]] for l in g)}

    def walk(start,omit=frozenset()):
        if start not in actual or start in omit:
            return {}
        seen={start:0}
        check=deque((start,))
        while check:
            x,y=check.popleft()
            for dx,dy,_,_ in cabo.DIR:
                b=(x+dx,y+dy)
                if b in actual and b not in seen and b not in omit:
                    seen[b]=seen[(x,y)]+1
                    check.append(b)
        return seen

    start,left,right=MARKS["arrival"],MARKS["sealed_left"],MARKS["sealed_right_stub"]
    d=walk(start)
    cabo.need(set(d)==actual==DRY and all(0<x<W-1 and 0<y<H-1 for x,y in d),"stray or unreachable cell")
    cabo.need(tuple(d[q] for q in MARKS.values())==EXPECTED
              and all(walk(q).get(start)==d[q] for q in MARKS.values()),"modified descent or return")
    jcut=BOX((20,20,23,28))
    back=walk(start,jcut)
    cabo.need(left not in back and right in back and left not in walk(right,jcut),
              "unknown right branch substitutes for the left approach")
    return d


def proof():
    old=boundary.receipt()
    cabo.need(old["outside_reference_only"]==8055 and old["interior_map_id"] is None
              and not old["emits_runtime_transition"] and old["triggers"]==0,"prior station door is active")
    reg=cabo.json_read(cabo.HERE/"extended_registry.json")
    catalog=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
    key="paldea:sv:zero_lab"
    row=reg["maps"][key]
    cabo.need(cabo.validate(reg).get(8056)==key and (row["owner"],row["state"],row["evidence"])==("paldea","reserved",cabo.PLAN)
              and [item["state"] for item in catalog["maps"] if item["key"]==key and item["id"]==8056]==["reference_only"],
              "Zero Lab no longer reference-only")
    g=geometry()
    b=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(b).attrs
    t=cabo.table(m["@data"],3,W,H,3)
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and t==tuple(v for l in g for v in l) and
              not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs")),"not detached RXDATA")
    d=verify([t[i*W*H:(i+1)*W*H] for i in range(3)],palette())
    return b,{"size":[W,H],"dry_cells":len(d),"steps_from_slope":{k:d[q] for k,q in MARKS.items()},
              "solid_plate_proxy_cells":len(PLATE),"sealed_caps":len(CAPS),"zero_lab_reference_only":8056,
              "right_branch_is_sealed_stub":True,"later_round_gallery_built":False,"lab_gate_built":False,
              "gate_opened":False,"side_seam_proven":False,"station_preimages_unchanged":old["source_hashes"],
              "geometry_sha256":cabo.sha(b),"actors":0,"events":0,"connections":0,"map_ids":0,
              "teleport":False,"installed":False}


def diagram():
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="672" height="500">',
       '<rect width="672" height="500" fill="#2b3442"/>',
       '<text x="15" y="23" fill="white" font-family="sans-serif" font-size="15">PALDEA | Descida pós-Estação 4 e placa marcada</text>']
    for x,y in sorted(ALL,key=lambda q:(q[1],q[0])):
        q=x,y
        c="#c17f49" if q in SEALED else "#8293c8" if q in PLATE else "#6b637d" if q in ROCKS else (
            "#adabae" if q in RIGHT_STUB and q in DRY else "#c6b99b" if q in DRY else "#47515f")
        s.append(f'<rect x="{15+10*x}" y="{35+10*y}" width="10" height="10" fill="{c}"/>')
    for k,(x,y) in MARKS.items():
        s.append(f'<circle cx="{20+10*x}" cy="{40+10*y}" r="3" fill="white"><title>{k}</title></circle>')
    s.extend(['<text x="15" y="492" fill="white" font-family="sans-serif" font-size="12">'
              'Laranja: limites selados | Azul: placa sólida de estudo | Sem viagem</text>','</svg>'])
    return "\n".join(s)+"\n"


class PlateSlope(unittest.TestCase):
    def edit(self,l,q,v,error):
        g=geometry()
        g[l][index(q)]=v
        with self.assertRaisesRegex(ValueError,error):
            verify(g,palette())

    def test_exits_return_and_reproducible_bytes(self):
        b,r=proof()
        self.assertEqual((b,r),proof())
        self.assertEqual((r["dry_cells"],r["steps_from_slope"]["sealed_left"]),(521,62))

    def test_three_caps_still_solid(self):
        for q in ((32,43),(0,11),(59,26)):
            self.edit(1,q,0,"sealed segment end")

    def test_plate_and_rocks_cannot_be_crossed(self):
        self.edit(1,(30,24),0,"plate or rock")
        self.edit(1,(16,24),0,"plate or rock")

    def test_right_stub_has_no_byway(self):
        self.edit(1,(60,26),0,"stray or unreachable")
        self.edit(1,(1,11),art.STONE,"stray or unreachable")

    def test_plate_is_a_generic_proxy(self):
        self.edit(2,(30,23),0,"plate or rock")
        self.assertNotIn("<image",diagram())

    def test_unproven_palette_not_accepted(self):
        self.edit(0,(32,42),1205,"uncertified Kanto")

    def test_distinct_stage_and_zero_lab_remains_unopened(self):
        _,r=proof()
        self.assertEqual(r["station_preimages_unchanged"],boundary.receipt()["source_hashes"])
        self.assertEqual((r["zero_lab_reference_only"],r["map_ids"],r["connections"]),(8056,0,0))
        self.assertFalse(r["lab_gate_built"])
        self.assertFalse(r["later_round_gallery_built"])
        self.assertFalse(r["gate_opened"])


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path)
    opt=cli.parse_args()
    t=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(PlateSlope))
    if not t.wasSuccessful() or t.testsRun!=7:
        raise SystemExit(1)
    b,r=proof()
    if opt.out:
        opt.out.mkdir(parents=True,exist_ok=False)
        (opt.out/"Area-Zero-Marked-Plate-Slope-QA.rxdata").write_bytes(b)
        (opt.out/"Area-Zero-Marked-Plate-Slope-Collision.svg").write_text(diagram(),encoding="utf-8")
        (opt.out/"receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13AG_ZERO_LAB_MARKED_SLOPE_OK "+json.dumps(r,sort_keys=True))
