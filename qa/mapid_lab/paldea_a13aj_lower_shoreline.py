"""A13aj: detached dry foot of the last ramp at the lower pool, no crossing."""
from collections import deque
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13ai_flat_gem_dry_turn as upper
import paldea_a13q_area_zero_west_trail as water_palette

cabo,art,box,ellipse=upper.cabo,upper.art,upper.box,upper.ellipse
W,H=58,40
WATER=water_palette.WATER
PARENT_SHA="b80218b22cd74985f7d3cc42c78a714554dc42c60da5d57107bb3e2cf289d0f0"
ALL=box((0,W-1,0,H-1))
RAMP=box((1,17,24,28))|box((13,19,19,26))
BANK=box((16,40,16,26))|box((28,48,19,26))|box((43,50,18,23))
POOL=(ellipse(39,10,15,11)|box((44,55,8,16))|box((51,55,13,22)))&ALL
ROCKS=box((22,24,23,24))|box((34,36,24,25))
CAPS=box((0,0,25,27))|box((51,51,21,23))
WET=POOL-CAPS
DRY=(RAMP|BANK)-POOL-ROCKS
MARKS={"dry_ramp_start":(1,26),"ramp_foot":(15,25),"first_near_shore":(23,18),
       "dry_rock_margin":(39,22),"water_edge_safe_stand":(46,20),"sealed_near_margin_end":(50,22)}
EXPECTED=(0,15,30,42,51,53)


def index(q):
    return q[0]+W*q[1]


def geometry():
    cabo.need(not DRY&(CAPS|WET|ROCKS) and not WET&CAPS,"bad shoreline split")
    floor,wall,top=[[0]*(W*H) for _ in range(3)]
    for q in ALL:
        x,y=q
        i=index(q)
        tex=art.STREET if q in BANK else art.DIRT
        floor[i]=WATER if q in WET else tex[(x+3*y+x*y)%len(tex)]
        wall[i]=art.CAP if q in CAPS else 0 if q in DRY or q in WET else art.STONE
    return floor,wall,top


def verify(g,land,water):
    low,mid,top=g
    p={int(k):v for k,v in land["passage"].items()}
    z={int(k):v for k,v in land["priority"].items()}
    cabo.need(land["palette_id"]==water["palette_slot"]==1 and water["palette_name"]=="Outside"
              and land["table_sha256"]==cabo.TABLE_HASHES
              and water["pass_table_sha256"]==cabo.TABLE_HASHES["@passages"]
              and water["used_passage_nibbles"].get(str(WATER))==15,"unverified water obstruction")
    p[WATER]=15
    cabo.need(all(len(l)==W*H for l in g) and
              all(v==WATER or v in art.DIRT+art.STREET and p[v]==z[v]==0 for v in low)
              and all(v in (0,art.CAP,art.STONE) for v in mid)
              and all(p[x]==15 for x in (art.STONE,art.CAP)) and not any(top),"uncertified Kanto tiles")
    cabo.need({q for q in ALL if mid[index(q)]==art.CAP}==CAPS,"opened a shoreline cap")
    cabo.need({q for q in ALL if low[index(q)]==WATER}==WET
              and all(mid[index(q)]==0 for q in WET),"water footprint changed or crossing implied")
    cabo.need(all(mid[index(q)]==art.STONE for q in ROCKS),"opened a rock obstacle")
    dry={q for q in ALL if all(not l[index(q)] or not p[l[index(q)]] for l in g)}

    def walk(a,omit=frozenset()):
        if a not in dry or a in omit:
            return {}
        d={a:0}
        todo=deque((a,))
        while todo:
            x,y=todo.popleft()
            for dx,dy,_,_ in cabo.DIR:
                q=x+dx,y+dy
                if q in dry and q not in d and q not in omit:
                    d[q]=d[(x,y)]+1
                    todo.append(q)
        return d

    a,end=MARKS["dry_ramp_start"],MARKS["sealed_near_margin_end"]
    d=walk(a)
    cabo.need(set(d)==dry==DRY and dry.isdisjoint(WET|CAPS)
              and all(0<x<W-1 and 0<y<H-1 for x,y in dry),"unverified dry cell or water bypass")
    cabo.need(tuple(d[q] for q in MARKS.values())==EXPECTED
              and all(walk(q).get(a)==d[q] for q in MARKS.values()),"shoreline route changed")
    near=MARKS["water_edge_safe_stand"]
    cabo.need(any((near[0]+dx,near[1]+dy) in WET for dx,dy,_,_ in cabo.DIR)
              and end not in walk(a,box((40,40,21,26))) and not any(walk(q) for q in WET|CAPS),
              "pool does not separate the dry approach")
    return d


def proof():
    old,receipt=upper.proof()
    cabo.need(cabo.sha(old)==receipt["geometry_sha256"]==PARENT_SHA and receipt["sealed_caps"]==2
              and receipt["water_tiles"]==0 and not receipt["paired_seam"] and receipt["zero_lab_reference_only"]==8056,
              "A13ai or closed previous ramp changed")
    g=geometry()
    b=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(b).attrs
    t=cabo.table(m["@data"],3,W,H,3)
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and t==tuple(v for l in g for v in l)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs")),
              "unexpected active map")
    land,water=water_palette.receipts()
    d=verify([t[i*W*H:(i+1)*W*H] for i in range(3)],land,water)
    return b,{"size":[W,H],"dry_cells":len(d),"blocked_water_tiles":len(WET),"sealed_caps":2,
              "steps_from_ramp":{k:d[q] for k,q in MARKS.items()},"geometry_sha256":cabo.sha(b),
              "A13ai_unchanged":PARENT_SHA,"zero_lab_reference_only":8056,"paired_seam":False,
              "water_crossing":False,"far_bank_built":False,"lab_gate_built":False,"events":0,"connections":0,
              "allocated_ids":0,"actors":0,"installed":False}


def diagram():
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="612" height="470">',
       '<rect width="612" height="470" fill="#2a3742"/>',
       '<text x="15" y="24" fill="white" font-family="sans-serif" font-size="15">PALDEA | Pé da rampa e margem inferior (QA)</text>']
    for x,y in sorted(ALL,key=lambda q:(q[1],q[0])):
        q=x,y
        c="#c1794b" if q in CAPS else "#487aa3" if q in WET else "#8c8099" if q in ROCKS else (
            "#b3b4c6" if q in DRY else "#485366")
        s.append(f'<rect x="{15+10*x}" y="{36+10*y}" width="10" height="10" fill="{c}"/>')
    for k,(x,y) in MARKS.items():
        s.append(f'<circle cx="{20+10*x}" cy="{41+10*y}" r="3" fill="white"><title>{k}</title></circle>')
    s.extend(['<text x="15" y="459" fill="white" font-family="sans-serif" font-size="12">'
              'Azul: água bloqueada | Laranja: limites selados | Somente margem próxima, sem viagem</text>','</svg>'])
    return "\n".join(s)+"\n"


class NearBank(unittest.TestCase):
    def edit(self,l,q,v,msg):
        g=geometry()
        g[l][index(q)]=v
        land,water=water_palette.receipts()
        with self.assertRaisesRegex(ValueError,msg):
            verify(g,land,water)

    def test_round_trip_and_safe_landings(self):
        b,r=proof()
        self.assertEqual((b,r),proof())
        self.assertEqual((r["dry_cells"],r["steps_from_ramp"]["sealed_near_margin_end"]),(362,53))
        self.assertEqual(r["blocked_water_tiles"],561)

    def test_caps_are_still_solid(self):
        for q in ((0,26),(51,22)):
            self.edit(1,q,0,"opened a shoreline cap")

    def test_pool_cannot_turn_into_a_dry_ford(self):
        self.edit(0,(39,10),art.DIRT[0],"water footprint")
        self.edit(1,(39,10),art.STONE,"water footprint")

    def test_water_cannot_become_walkable_via_palette_mutation(self):
        land,water=water_palette.receipts()
        with self.assertRaisesRegex(ValueError,"unverified water obstruction"):
            verify(geometry(),land,water|{"used_passage_nibbles":{str(WATER):0}})

    def test_rocks_and_unverified_bank_tiles(self):
        self.edit(1,(23,23),0,"rock obstacle")
        self.edit(1,(57,35),0,"unverified dry cell")

    def test_no_gate_seam_or_far_bank(self):
        _,r=proof()
        self.assertEqual((r["zero_lab_reference_only"],r["allocated_ids"],r["connections"]),(8056,0,0))
        for key in ("paired_seam","water_crossing","far_bank_built","lab_gate_built","installed"):
            self.assertFalse(r[key])

    def test_old_ramp_and_no_imported_media(self):
        _,r=proof()
        self.assertEqual(r["A13ai_unchanged"],PARENT_SHA)
        self.assertNotIn("<image",diagram())


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path)
    a=cli.parse_args()
    t=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(NearBank))
    if not t.wasSuccessful() or t.testsRun!=7:
        raise SystemExit(1)
    b,r=proof()
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/"Area-Zero-Lower-Near-Bank-QA.rxdata").write_bytes(b)
        (a.out/"Area-Zero-Lower-Near-Bank-Collision.svg").write_text(diagram(),encoding="utf-8")
        (a.out/"receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13AJ_LOWER_NEAR_BANK_OK "+json.dumps(r,sort_keys=True))
