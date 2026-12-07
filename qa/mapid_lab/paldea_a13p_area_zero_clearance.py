"""A13p: original dry arrival clearing, with no installed endpoints."""
from collections import deque
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13b_east_three_quarry as shapes
import paldea_a13m_zero_gate_exterior as gate

cabo,art,BOX=gate.cabo,gate.art,gate.BOX
W,H=54,37
STONE,CAP=art.STONE,art.CAP
GRASS=(385,386,387,388,389)
GATE_SHA="34c6f9940021302b655cc0cafd95da6ee1f5efede0df8b15acd99b375f0c74f8"
REFS=(("zero_gate",8050,"Zero Gate"),("area_zero_descent",8051,"Descida da Área Zero"),
      ("research_station_1",8052,"Estação de pesquisa 1"))
ALL=BOX((0,W-1,0,H-1))
CAPS={"arrival_placeholder":{(x,0) for x in (42,43,44)},
      "closed_west_trail":{(0,y) for y in (27,28,29)}}
BLOCKS=set().union(*CAPS.values())
HIGHLAND=BOX((41,45,1,16))
GLADE=shapes.ellipse(36,18,12,8)
TRAIL=(BOX((25,31,18,22))|BOX((20,26,21,26))|BOX((14,22,23,27))|
       BOX((11,15,24,29))|BOX((1,13,27,30)))
TREE_AT=((31,14),(38,22),(23,24),(15,17),(8,23))
TREES={(x+i,y+j):t for x,y in TREE_AT for j,row in enumerate(art.STAMPS["tree"]) for i,t in enumerate(row)}
DRY=(HIGHLAND|GLADE|TRAIL)-set(TREES)
PAD=BOX((35,39,16,19))
MARKS={"arrival_pad":(37,17),"high_neck":(43,1),"grass_rim_view":(33,11),
       "south_meadow":(35,20),"trail_begin":(26,21),"west_bend":(21,24),
       "trail_shelf":(13,26),"closed_west_face":(1,28)}


def index(q):
    return q[0]+W*q[1]


def geometry():
    planes=[[0]*(W*H) for _ in range(3)]
    for x,y in ALL:
        q=x,y
        i=index(q)
        floor=art.DIRT if q in TRAIL else GRASS
        planes[0][i]=floor[(x+5*y+x*y)%len(floor)]
        planes[1][i]=CAP if q in BLOCKS else 0 if q in DRY else STONE
        planes[2][i]=TREES.get(q,0)
    return planes


def scan(planes, masks, start, omit=frozenset()):
    def clear(q,bit):
        return q in ALL and q not in omit and all(
            not layer[index(q)] or masks[layer[index(q)]]&bit==0 for layer in planes
        )
    if not clear(start,15):
        return {}
    got={start:0}
    todo=deque([start])
    while todo:
        a=todo.popleft()
        for dx,dy,outgoing,incoming in cabo.DIR:
            b=a[0]+dx,a[1]+dy
            if b not in got and clear(a,outgoing) and clear(b,incoming):
                got[b]=got[a]+1
                todo.append(b)
    return got


def verify(planes,receipt):
    cabo.need(len(planes)==3 and all(len(a)==W*H for a in planes),"malformed clearing")
    lower,middle,upper=planes
    p={int(k):v for k,v in receipt["passage"].items()}
    z={int(k):v for k,v in receipt["priority"].items()}
    cabo.need(receipt["palette_id"]==1 and receipt["table_sha256"]==cabo.TABLE_HASHES
              and all(t in GRASS+art.DIRT and p.get(t)==z.get(t)==0 for t in lower)
              and all(t in (0,STONE,CAP) for t in middle) and p.get(STONE)==p.get(CAP)==15
              and all(t==0 or t in set(TREES.values()) and p.get(t)==15 for t in upper),
              "not verified Kanto Outside tiles")
    cabo.need({q for q in ALL if middle[index(q)]==CAP}==BLOCKS,"opened arrival or trail cap")
    cabo.need({q for q in ALL if upper[index(q)]}==set(TREES) and
              all(upper[index(q)]==tile and middle[index(q)]==STONE for q,tile in TREES.items()),
              "canopy missing or replacing collision")
    cabo.need({q for q in ALL if lower[index(q)] in art.DIRT}==TRAIL,"dirt trail footprint drift")
    dry={q for q in ALL if all(not layer[index(q)] or p[layer[index(q)]]==0 for layer in planes)}
    start=MARKS["arrival_pad"]
    seen=scan(planes,p,start)
    cabo.need(set(seen)==dry==DRY,"lost dry contact or added stray ledge")
    cabo.need(PAD<=dry and all(q in seen for q in MARKS.values()),"launch pad or landmark blocked")
    cabo.need(not any(q[0] in (0,W-1) or q[1] in (0,H-1) for q in seen),"unreviewed exterior edge")
    cabo.need(tuple(seen[q] for q in MARKS.values())==(0,22,10,5,15,23,33,47)
              and all(scan(planes,p,q).get(start)==seen[q] for q in MARKS.values()),
              "changed first clearance and trail routes")
    cabo.need(MARKS["closed_west_face"] not in scan(planes,p,start,BOX((10,10,27,30)))
              and MARKS["high_neck"] not in scan(planes,p,start,BOX((41,45,5,5))),
              "cliff edge bypasses a controlled bend")
    return seen


def protect_reservations():
    reg=cabo.json_read(cabo.HERE/"extended_registry.json")
    catalog=cabo.json_read(cabo.HERE/"paldea_lab_candidate.json")
    owners=cabo.validate(reg)
    cabo.need(catalog["owner"]=="paldea","incorrect map owner")
    for slug,id_,name in REFS:
        key="paldea:sv:"+slug
        expected={"id":id_,"key":key,"name":name,"source_code":"named_area","state":"reference_only"}
        row=reg["maps"].get(key,{})
        cabo.need(owners.get(id_)==key and (row.get("owner"),row.get("state"),row.get("evidence"))
                  ==("paldea","reserved",cabo.PLAN) and
                  [v for v in catalog["maps"] if v["id"]==id_ or v["key"]==key]==[expected],
                  "changed Portal, Descida or Estação 1 reference")


def pack_and_prove():
    protect_reservations()
    old=gate.proof()
    cabo.need(old["geometry_sha256"]==GATE_SHA and old["sealed_caps"]==2 and
              not old["story_or_descent_enabled"],"Zero Gate exterior must stay intact")
    p0=geometry()
    blob=cabo.pack({"width":W,"height":H},1,p0)
    room=cabo.loads(blob).attrs
    cabo.need((room["@width"],room["@height"],room["@tileset_id"])==(W,H,1)
              and not any(room[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs")),
              "clearance map alters runtime state")
    decoded=cabo.table(room["@data"],3,W,H,3)
    cabo.need(decoded==tuple(t for layer in p0 for t in layer),"changed packed map tile planes")
    p1=[decoded[j*W*H:(j+1)*W*H] for j in range(3)]
    steps=verify(p1,gate.receipt())
    digest=cabo.sha(blob)
    cabo.need(digest!=GATE_SHA,"wrong arrival map")
    return blob,{"size":[W,H],"palette_slot":1,"geometry_sha256":digest,"arrival_reference_only":8051,
                 "unlinked_reserved":[8050,8052],"upstream_gate_sha256":GATE_SHA,"dry_cells":len(steps),
                 "arrival_flat_clear_cells":len(PAD),"tree_stands":len(TREE_AT),
                 "steps_from_arrival":{name:steps[q] for name,q in MARKS.items()},"sealed_caps":len(CAPS),
                 "transfers":0,"map_allocations":0,"events":0,"actors":0,"encounters":0,"installed":False}


def schematic():
    """A symbolic collision diagram; does not include sprites or game captures."""
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="756" height="583" viewBox="0 0 756 583">',
       '<rect width="756" height="583" fill="#171f23"/>',
       '<text x="20" y="27" fill="white" font-size="16" font-family="sans-serif">PALDEA | Area Zero arrival collision diagram</text>']
    for x,y in sorted(ALL,key=lambda q:(q[1],q[0])):
        q=x,y
        color="#d7833b" if q in BLOCKS else "#203b31" if q in TREES else (
              "#c6b578" if q in DRY and q in TRAIL else "#81a959" if q in DRY else
              ("#56616b" if (x+2*y)%5 else "#49565f"))
        s.append(f'<rect x="{20+13*x}" y="{42+13*y}" width="13" height="13" fill="{color}"/>')
    for name,(x,y) in MARKS.items():
        s.append(f'<circle cx="{26+13*x}" cy="{48+13*y}" r="4" fill="#f7f7ee"><title>{name}</title></circle>')
    s.extend(['<text x="20" y="553" fill="#e7ead5" font-size="14" font-family="sans-serif">'
              'Green: clearance | Sand: path | Grey: cliffs | Orange: sealed endpoints</text>',
              '<text x="20" y="576" fill="#c4d4df" font-size="12" font-family="sans-serif">'
              'Kanto tiles used in map data; symbolic colors here. Not installed in game.</text>','</svg>'])
    return "\n".join(s)+"\n"


class Arrival(unittest.TestCase):
    def mutate(self,plane,q,t,message):
        g=geometry()
        g[plane][index(q)]=t
        with self.assertRaisesRegex(ValueError,message):
            verify(g,gate.receipt())

    def test_round_trip_and_distinct_west_path(self):
        previous=pack_and_prove()
        self.assertEqual(previous,pack_and_prove())
        _, a=previous
        self.assertEqual(a["dry_cells"],463)
        self.assertEqual(a["steps_from_arrival"]["closed_west_face"],47)
        self.assertFalse(a["installed"])

    def test_ends_inert(self):
        self.mutate(1,(43,0),0,"opened arrival or trail cap")
        self.mutate(1,(0,28),0,"opened arrival or trail cap")

    def test_outer_cliff_and_bypass_blocked(self):
        self.mutate(1,(53,18),0,"lost dry contact")
        self.mutate(1,(10,26),0,"lost dry contact")

    def test_clear_pad(self):
        self.mutate(1,MARKS["arrival_pad"],STONE,"lost dry contact")

    def test_tree_masks_not_decoration_only(self):
        self.mutate(1,TREE_AT[0],0,"canopy missing")
        self.mutate(2,TREE_AT[0],0,"canopy missing")

    def test_dry_floor_not_water(self):
        self.mutate(0,(16,25),96,"not verified Kanto")
        self.mutate(0,(16,25),GRASS[0],"dirt trail footprint drift")

    def test_schematic_no_external_sprites(self):
        s=schematic()
        self.assertNotIn("<script",s)
        self.assertNotIn("<image",s)
        self.assertIn("Not installed in game",s)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,help="new folder for detached QA artifacts")
    args=cli.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Arrival))
    if not r.wasSuccessful() or r.testsRun!=7:
        raise SystemExit(1)
    blob,stats=pack_and_prove()
    if args.out:
        args.out.mkdir(parents=True,exist_ok=False)
        (args.out/"Area-Zero-Arrival-QA.rxdata").write_bytes(blob)
        (args.out/"Area-Zero-Arrival-Collision.svg").write_text(schematic(),encoding="utf-8")
        (args.out/"receipt.json").write_text(json.dumps(stats,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13P_AREA_ZERO_DRY_CLEARANCE_OK "+json.dumps(stats,sort_keys=True))
