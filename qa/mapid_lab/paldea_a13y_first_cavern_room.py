"""A13y: authored topological study of the first main cavern room."""
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13x_main_cavern_mouth as mouth

cabo,art,BOX=mouth.cabo,mouth.art,mouth.BOX
W,H=62,40
OUTSIDE_SHA="5a107ef8fc19802c64ae33f1db7c7a8f1ab15022da7b556789085b93bebb1a5c"
ALL=BOX((0,W-1,0,H-1))
GRAVEL=BOX((10,15,30,38))|BOX((10,17,24,32))|BOX((15,42,24,29))
LOOKOUT=BOX((35,49,17,30))
DESCENT=BOX((41,46,8,17))|BOX((41,44,1,9))
DRY=GRAVEL|LOOKOUT|DESCENT
SHAFT=BOX((51,59,12,34))|BOX((49,57,31,33))
LEDGE=(BOX((50,50,17,30))|BOX((46,50,31,31)))-SHAFT
PROXIES=BOX((54,56,19,22))|BOX((51,52,27,29))|BOX((56,57,28,30))
CAPS={"entry":BOX((11,13,H-1,H-1)),"deeper_path":BOX((41,43,0,0))}
SEALED=set().union(*CAPS.values())
MARKS={"entry_inner":(12,38),"right_turn":(12,28),"open_gallery":(30,27),
       "overlook_inner":(48,22),"left_return":(43,16),"before_next_descent":(42,1)}
WALK=(0,10,29,52,53,67)
CUTS=(BOX((25,25,24,29)),BOX((41,46,13,13)))


def idx(q):
    return q[0]+W*q[1]


def geometry():
    cabo.need(not DRY&(SHAFT|LEDGE|SEALED) and PROXIES<=SHAFT,"bad level separation")
    floor,middle,detail=[[0]*(W*H) for _ in range(3)]
    for q in ALL:
        x,y=q
        i=idx(q)
        tx=art.STREET if q in LOOKOUT-GRAVEL or q in SHAFT else art.DIRT
        floor[i]=tx[(x+2*y+x*y)%len(tx)]
        middle[i]=art.CAP if q in SEALED else 0 if q in DRY else art.STONE
        # Solid Kanto rock, not original crystal art and not a reachable lower floor.
        detail[i]=art.STONE if q in PROXIES else 0
    return floor,middle,detail


def verify(g,r):
    low,mid,top=g
    p={int(k):v for k,v in r["passage"].items()}
    z={int(k):v for k,v in r["priority"].items()}
    cabo.need(len(g)==3 and all(len(l)==W*H for l in g)
              and r["palette_id"]==1 and r["table_sha256"]==cabo.TABLE_HASHES
              and all(t in art.DIRT+art.STREET and p[t]==z[t]==0 for t in low)
              and all(t in (0,art.STONE,art.CAP) for t in mid)
              and all(t in (0,art.STONE) for t in top)
              and p[art.STONE]==p[art.CAP]==15 and z[art.STONE]==z[art.CAP]==0,
              "unverified palette or collision")
    cabo.need({q for q in ALL if mid[idx(q)]==art.CAP}==SEALED,"opened cavern cap")
    cabo.need(all(mid[idx(q)]==art.STONE for q in SHAFT|LEDGE),"walkable abyss or ledge")
    cabo.need({q for q in ALL if top[idx(q)]}==PROXIES,"moved stone proxy")
    actual={q for q in ALL if all(not plane[idx(q)] or not p[plane[idx(q)]] for plane in g)}
    cabo.need(actual==DRY and not any(x in (0,W-1) or y in (0,H-1) for x,y in actual),
              "unproved floor or wall shortcut")
    start,end=MARKS["entry_inner"],MARKS["before_next_descent"]
    flood=mouth_flood(g,p)
    d=flood(start)
    cabo.need(set(d)==actual and tuple(d[q] for q in MARKS.values())==WALK
              and all(flood(q).get(start)==d[q] for q in MARKS.values()),"wrong chamber topology")
    cabo.need(all(end not in flood(start,cut) for cut in CUTS),"gallery or descent bypass")
    return d


def mouth_flood(g,p):
    from collections import deque

    def run(start,omitted=frozenset()):
        def allowed(q,bit):
            return q in ALL and q not in omitted and not any(l[idx(q)] and p[l[idx(q)]]&bit for l in g)
        if not allowed(start,15):
            return {}
        seen={start:0}
        pending=deque((start,))
        while pending:
            a=pending.popleft()
            for dx,dy,out,back in cabo.DIR:
                b=a[0]+dx,a[1]+dy
                if b not in seen and allowed(a,out) and allowed(b,back):
                    seen[b]=seen[a]+1
                    pending.append(b)
        return seen
    return run


def upstream():
    # Re-pack the exact previous terrain and reuse reference-only registry checks.
    g=mouth.geometry()
    b=cabo.pack({"width":mouth.W,"height":mouth.H},1,g)
    cabo.need(cabo.sha(b)==OUTSIDE_SHA and mouth.SEALED.isdisjoint(mouth.DRY),"outside mouth changed")
    registry=cabo.json_read(cabo.HERE/"extended_registry.json")
    candidate=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
    key="paldea:sv:research_station_4"
    cabo.need(cabo.validate(registry).get(8055)==key
              and registry["maps"][key]["state"]=="reserved"
              and [r["state"] for r in candidate["maps"] if r["id"]==8055]==["reference_only"],
              "Station 4 is no longer only a reference")
    return cabo.sha(b)


def palette():
    return mouth.station.prior.trail.landing.gate.receipt()


def pack_and_prove():
    g=geometry()
    b=cabo.pack({"width":W,"height":H},1,g)
    m=cabo.loads(b).attrs
    t=cabo.table(m["@data"],3,W,H,3)
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,1)
              and t==tuple(v for plane in g for v in plane)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs")),
              "unexpected active game data")
    d=verify([t[i*W*H:(i+1)*W*H] for i in range(3)],palette())
    return b,{"size":[W,H],"dry_cells":len(d),"blocked_shaft_cells":len(SHAFT),
              "blocked_ledge_tiles":len(LEDGE),"blocked_stone_proxy_cells":len(PROXIES),
              "steps_from_entrance":{name:d[q] for name,q in MARKS.items()},
              "sealed_caps":len(CAPS),"prior_exterior_geometry_sha256":upstream(),
              "geometry_sha256":cabo.sha(b),"station_4_reference_only":8055,
              "station_4_built":False,"edge_alignment_claimed":False,"events":0,
              "actors":0,"map_allocations":0,"connections":0,"encounters":0,"installed":False}


def schematic():
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="652" height="466">',
       '<rect width="652" height="466" fill="#262e3c"/>',
       '<text x="16" y="24" fill="white" font-family="sans-serif" font-size="15">PALDEA | Primeira sala da caverna principal (QA)</text>']
    for x,y in sorted(ALL,key=lambda q:(q[1],q[0])):
        q=x,y
        col="#bd7950" if q in SEALED else "#859dde" if q in PROXIES else "#536d86" if q in LEDGE else (
            "#252439" if q in SHAFT else "#b9a580" if q in DRY else "#405066")
        s.append(f'<rect x="{16+10*x}" y="{34+10*y}" width="10" height="10" fill="{col}"/>')
    for name,(x,y) in MARKS.items():
        s.append(f'<circle cx="{21+10*x}" cy="{39+10*y}" r="3" fill="#fff"><title>{name}</title></circle>')
    s.extend(['<text x="16" y="455" fill="#fff" font-family="sans-serif" font-size="12">'
              'Areia: piso seco | Rochas azuis: proxies | Laranja: limites selados | Sem viagem</text>','</svg>'])
    return "\n".join(s)+"\n"


class FirstCavernRoom(unittest.TestCase):
    def edit(self,layer,point,tile,error):
        g=geometry()
        g[layer][idx(point)]=tile
        with self.assertRaisesRegex(ValueError,error):
            verify(g,palette())

    def test_reproducible_room_and_bidirectional_route(self):
        b,r=pack_and_prove()
        self.assertEqual((b,r),pack_and_prove())
        self.assertEqual((r["dry_cells"],r["steps_from_entrance"]["before_next_descent"]),(502,67))
        self.assertFalse(r["station_4_built"])

    def test_both_caps_closed(self):
        for pos in ((12,39),(42,0)):
            self.edit(1,pos,0,"opened cavern cap")

    def test_ledge_and_abyss_are_not_walkable(self):
        for pos in ((50,22),(53,22)):
            self.edit(1,pos,0,"walkable abyss or ledge")

    def test_crystal_shapes_are_only_detached_stone(self):
        self.edit(2,(55,20),0,"moved stone proxy")
        self.edit(2,(48,22),art.STONE,"moved stone proxy")

    def test_no_alternate_outer_route_or_missing_turn(self):
        self.edit(1,(9,33),0,"unproved floor or wall shortcut")
        self.edit(1,(30,27),art.STONE,"unproved floor or wall shortcut")

    def test_no_unverified_donor_tiles(self):
        self.edit(0,(12,28),1205,"unverified palette")

    def test_prior_mouth_stays_closed_and_no_media_is_embedded(self):
        self.assertEqual(upstream(),OUTSIDE_SHA)
        self.assertNotIn("<image",schematic())
        self.assertIn("Sem viagem",schematic())


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path)
    a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(FirstCavernRoom))
    if not r.wasSuccessful() or r.testsRun!=7:
        raise SystemExit(1)
    b,proof=pack_and_prove()
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/"Area-Zero-First-Cavern-Room-QA.rxdata").write_bytes(b)
        (a.out/"Area-Zero-First-Cavern-Room-Collision.svg").write_text(schematic(),encoding="utf-8")
        (a.out/"receipt.json").write_text(json.dumps(proof,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13Y_FIRST_CAVERN_ROOM_OK "+json.dumps(proof,sort_keys=True))
