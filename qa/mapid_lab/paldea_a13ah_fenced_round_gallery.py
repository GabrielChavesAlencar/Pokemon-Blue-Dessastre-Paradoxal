"""A13ah: round dry shelf, solid rim, and the sole forward-right ramp."""
from collections import deque
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13ag_zero_lab_marked_slope as upper
from paldea_a13b_east_three_quarry import ellipse

cabo,art,box=upper.cabo,upper.art,upper.BOX
W,H=66,44
PARENT_SHA="4dbbc0e56e9d63037b47e196b227dfb154228cffa2910f67df301008df4de21b"
ALL=box((0,W-1,0,H-1))
OUTER=ellipse(29,25,17,12)
INNER=ellipse(29,25,15,10)
ENTRY=box((25,29,30,42))
RAMP=box((39,43,14,24))|box((41,46,8,16))|box((43,46,1,9))
RIM=OUTER-INNER-ENTRY-RAMP
STONES=box((18,20,24,25))|box((31,34,20,21))
DRY=(INNER|ENTRY|RAMP)-STONES
CAPS={"arrival":box((26,28,43,43)),"deeper_ramp":box((43,45,0,0))}
SEALED=set().union(*CAPS.values())
NECK=box((41,46,11,11))
MARKS={"arrival":(27,42),"shelf_neck":(27,35),"round_floor":(29,25),"inner_rim":(16,25),
       "forward_right_gap":(41,21),"ramp_turn":(43,12),"closed_ramp_end":(44,1)}
EXPECTED=(0,7,19,28,35,46,58)


def index(q):
    return q[0]+W*q[1]


def geometry():
    cabo.need(SEALED.isdisjoint(DRY) and RIM.isdisjoint(DRY) and STONES<=INNER,"invalid shelf layout")
    floor,solid,detail=[[0]*(W*H) for _ in range(3)]
    for q in ALL:
        x,y=q
        i=index(q)
        tx=art.STREET if q in INNER else art.DIRT
        floor[i]=tx[(x+3*y+x*y)%len(tx)]
        solid[i]=art.CAP if q in SEALED else 0 if q in DRY else art.STONE
        detail[i]=art.STONE if q in RIM else 0
    return floor,solid,detail


def verify(g):
    low,mid,top=g
    r=upper.palette()
    p={int(k):v for k,v in r["passage"].items()}
    z={int(k):v for k,v in r["priority"].items()}
    cabo.need(r["palette_id"]==1 and r["table_sha256"]==cabo.TABLE_HASHES
              and all(len(l)==W*H for l in g) and all(t in art.DIRT+art.STREET and p[t]==z[t]==0 for t in low)
              and all(t in (0,art.STONE,art.CAP) for t in mid) and all(t in (0,art.STONE) for t in top)
              and p[art.STONE]==p[art.CAP]==15 and z[art.STONE]==z[art.CAP]==0,"uncertified Kanto palette")
    cabo.need({q for q in ALL if mid[index(q)]==art.CAP}==SEALED,"opened a gallery lid")
    cabo.need({q for q in ALL if top[index(q)]==art.STONE}==RIM
              and all(mid[index(q)]==art.STONE for q in RIM|STONES),"breached solid rim or stones")
    dry={q for q in ALL if not any(l[index(q)] and p[l[index(q)]] for l in g)}

    def walk(a,without=frozenset()):
        if a not in dry or a in without:
            return {}
        d={a:0}
        todo=deque((a,))
        while todo:
            x,y=todo.popleft()
            for dx,dy,_,_ in cabo.DIR:
                v=x+dx,y+dy
                if v in dry and v not in d and v not in without:
                    d[v]=d[(x,y)]+1
                    todo.append(v)
        return d

    a,b=MARKS["arrival"],MARKS["closed_ramp_end"]
    d=walk(a)
    cabo.need(set(d)==dry==DRY and not any(x in (0,W-1) or y in (0,H-1) for x,y in d),"stray dry cell or cliff bypass")
    cabo.need(tuple(d[q] for q in MARKS.values())==EXPECTED and all(walk(q).get(a)==d[q] for q in MARKS.values()),
              "gallery landmark or return changed")
    # Departing the round room requires the sole forward-right neck. It can be walked in either direction.
    cabo.need(b not in walk(a,NECK) and a not in walk(b,NECK)
              and MARKS["round_floor"] in walk(a,NECK),"alternate descent around the round rim")
    return d


def build():
    old,prior=upper.proof()
    cabo.need(cabo.sha(old)==prior["geometry_sha256"]==PARENT_SHA and prior["sealed_caps"]==3
              and prior["zero_lab_reference_only"]==8056 and prior["connections"]==0
              and not prior["side_seam_proven"],"A13ag preimage or closed left end changed")
    g=geometry()
    b=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(b).attrs
    t=cabo.table(m["@data"],3,W,H,3)
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and t==tuple(v for l in g for v in l)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs")),
              "unexpected active map content")
    d=verify([t[i*W*H:(i+1)*W*H] for i in range(3)])
    return b,{"size":[W,H],"dry_cells":len(d),"solid_rim_proxy_tiles":len(RIM),"sealed_caps":len(CAPS),
              "steps_from_arrival":{k:d[q] for k,q in MARKS.items()},"A13ag_unchanged":PARENT_SHA,
              "geometry_sha256":cabo.sha(b),"zero_lab_reference_only":8056,"flat_gem_built":False,
              "lower_water_built":False,"lab_gate_built":False,"cliff_drop_allowed":False,
              "original_coordinates_claimed":False,"paired_seam":False,"actors":0,"events":0,
              "connections":0,"map_ids":0,"installed":False}


def diagram():
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="692" height="500">',
       '<rect width="692" height="500" fill="#273443"/>',
       '<text x="15" y="24" fill="white" font-family="sans-serif" font-size="15">PALDEA | Galeria circular com borda sólida</text>']
    for x,y in sorted(ALL,key=lambda p:(p[1],p[0])):
        q=x,y
        c="#b67143" if q in SEALED else "#8991ad" if q in RIM else "#635e7a" if q in STONES else (
            "#bbac8e" if q in RAMP and q in DRY else "#aeb4c8" if q in DRY else "#425167")
        s.append(f'<rect x="{15+10*x}" y="{36+10*y}" width="10" height="10" fill="{c}"/>')
    for name,(x,y) in MARKS.items():
        s.append(f'<circle cx="{20+10*x}" cy="{41+10*y}" r="3" fill="#fff"><title>{name}</title></circle>')
    s.extend(['<text x="15" y="493" fill="white" font-family="sans-serif" font-size="12">'
              'Roxo: borda sólida | Areia: começo da descida | Laranja: limites selados | Sem viagem</text>','</svg>'])
    return "\n".join(s)+"\n"


class RoundShelf(unittest.TestCase):
    def edit(self,l,q,v,msg):
        g=geometry()
        g[l][index(q)]=v
        with self.assertRaisesRegex(ValueError,msg):
            verify(g)

    def test_complete_gallery_and_return(self):
        b,r=build()
        self.assertEqual((b,r),build())
        self.assertEqual((r["dry_cells"],r["steps_from_arrival"]["closed_ramp_end"]),(594,58))

    def test_both_caps_remain_closed(self):
        for p in ((27,43),(44,0)):
            self.edit(1,p,0,"opened a gallery lid")

    def test_rock_rim_blocks_cliff_drop(self):
        self.edit(1,(29,13),0,"breached solid rim")
        self.edit(2,(29,13),0,"breached solid rim")

    def test_no_other_gap_or_detached_dry_tile(self):
        self.edit(1,(20,11),0,"stray dry cell")
        self.edit(1,(43,12),art.STONE,"stray dry cell")

    def test_locked_terrace_behind_stones(self):
        self.edit(1,(19,24),0,"breached solid rim")

    def test_bad_palette_or_source_capture_embedding_rejected(self):
        self.edit(0,(27,42),1205,"uncertified Kanto")
        self.assertNotIn("<image",diagram())

    def test_prior_hash_preserved_and_no_lab_gate(self):
        _,r=build()
        self.assertEqual((r["A13ag_unchanged"],r["zero_lab_reference_only"]),(PARENT_SHA,8056))
        for k in ("lower_water_built","flat_gem_built","lab_gate_built","paired_seam","installed"):
            self.assertFalse(r[k])
        self.assertEqual((r["map_ids"],r["connections"],r["events"]),(0,0,0))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path)
    a=cli.parse_args()
    t=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(RoundShelf))
    if not t.wasSuccessful() or t.testsRun!=7:
        raise SystemExit(1)
    b,r=build()
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/"Area-Zero-Round-Gallery-QA.rxdata").write_bytes(b)
        (a.out/"Area-Zero-Round-Gallery-Collision.svg").write_text(diagram(),encoding="utf-8")
        (a.out/"receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13AH_FENCED_ROUND_GALLERY_OK "+json.dumps(r,sort_keys=True))
