"""A13s: detached Station 1 room on the verified Kanto Museum interior palette."""
from collections import deque
import argparse
import json
from pathlib import Path
import unittest

import paldea_academy_foyer as indoor
import paldea_a13r_station_one_exterior as exterior

cabo=indoor.cabo
BOX=exterior.BOX
W,H=32,24
WALL=indoor.WALL
FLOOR=(387,395,396,397,398)
WALL_RECEIPT=cabo.HERE/"paldea_academy_foyer_palette_receipt.json"
EXT_SHA="8fada3d4a5b258edb52a6740464b4d9da1e6377198449c023e5dd2320d70e3e3"
ALL=BOX((0,W-1,0,H-1))
ROOM=BOX((5,26,4,20))|BOX((8,23,3,21))|BOX((11,20,21,22))|BOX((3,28,8,17))
EXIT_CAP={(x,H-1) for x in (14,15,16)}
APRONS=BOX((10,21,3,3))|BOX((10,10,4,9))|BOX((21,21,4,9))|BOX((10,13,9,9))|BOX((18,21,9,9))
CENTER_STEP={(x,9) for x in (14,15,16,17)}
PLATFORM=BOX((11,20,4,8))
MARK_RING=exterior.trail.OVAL(25,17,2,2)-exterior.trail.OVAL(25,17,1,1)
# Proxies composed from already-audited Museum furniture. No donor laboratory pixels.
PROPS={
    "console":((14,5),((451,452,453,454),(459,460,461,462))),
    "west_equipment":((6,5),((451,452,453),(459,460,461))),
    "east_equipment":((23,5),((452,453,454),(460,461,462))),
    "inert_side_rest_footprint":((25,12),((536,537,538),)),
    "west_shelving":((4,12),((536,537,538),)),
    "small_workbench":((5,16),((525,526),)),
}
MOTIF={(x+i,y+j):v for ((x,y),rows) in PROPS.values() for j,row in enumerate(rows) for i,v in enumerate(row)}
WALLS=(ALL-ROOM)|APRONS
DRY=ROOM-APRONS-set(MOTIF)
LANDMARKS={"sealed_entry_front":(15,22),"lower_hall":(15,15),"center_step_front":(15,10),
           "platform":(15,8),"console_front":(15,7),"west_tanks":(8,7),"east_tanks":(24,7),
           "side_rest_front":(26,13),"inert_round_floor_mark":(25,17),"west_storage_front":(5,13)}
STEPS=(0,7,12,14,15,22,24,20,15,19)


def idx(q):
    return q[0]+q[1]*W


def geometry():
    cabo.need(set(MOTIF)<=ROOM-APRONS and (CENTER_STEP|MARK_RING)<=DRY
              and not CENTER_STEP&PLATFORM and EXIT_CAP<=WALLS,"overlapping lab shell or furniture")
    g=[[0]*(W*H) for _ in range(3)]
    for x,y in ALL:
        q=x,y
        n=idx(q)
        g[0][n]=395 if q in MARK_RING else 398 if q in PLATFORM else FLOOR[(x+3*y+x*y)%len(FLOOR)]
        g[1][n]=WALL if q in WALLS else MOTIF.get(q,0)
        g[2][n]=391 if q in CENTER_STEP else 0
    return g


def flood(g,m,start,omit=frozenset()):
    def allowed(q,d):
        return q in ALL and q not in omit and not any(l[idx(q)] and m[l[idx(q)]]&d for l in g)
    if not allowed(start,15):
        return {}
    d={start:0}
    queue=deque((start,))
    while queue:
        a=queue.popleft()
        for dx,dy,outgoing,incoming in cabo.DIR:
            b=a[0]+dx,a[1]+dy
            if b not in d and allowed(a,outgoing) and allowed(b,incoming):
                d[b]=d[a]+1
                queue.append(b)
    return d


def receipt():
    return cabo.json_read(WALL_RECEIPT)


def verify(g,r):
    cabo.need(len(g)==3 and all(len(l)==W*H for l in g),"malformed Museum room")
    low,mid,high=g
    p={int(k):v for k,v in r["passage"].items()}
    z={int(k):v for k,v in r["priority"].items()}
    cabo.need(r["anchor_map"]=="Data/Map029.rxdata" and r["anchor_name"]=="Pewter Museum"
              and r["table_sha256"]==indoor.TABLES
              and r["proof"]["palette_id"]==indoor.SLOT and r["proof"]["palette_art_sha256"]==indoor.ART_SHA
              and all(v in FLOOR and p.get(v)==z.get(v)==0 for v in low)
              and all(v==0 or p.get(v)==15 and z.get(v)==0 for v in mid)
              and all(v in (0,391) for v in high) and p.get(391)==0 and z.get(391)==1,
              "unverified Kanto Museum palette")
    cabo.need(all(mid[idx(q)]==WALL for q in EXIT_CAP),"sealed entry opened")
    cabo.need({q for q in ALL if mid[idx(q)]==WALL}==WALLS,"wall or platform apron opened")
    cabo.need({q for q in ALL if high[idx(q)]}==CENTER_STEP,"raised approach marking changed")
    cabo.need(all(mid[idx(q)]==v for q,v in MOTIF.items())
              and {q for q in ALL if mid[idx(q)] not in (0,WALL)}==set(MOTIF),"inert furnishing changed")
    cabo.need(all(low[idx(q)]==395 and mid[idx(q)]==high[idx(q)]==0 for q in MARK_RING),
              "floor marker is not an inert flush ring")
    entry=LANDMARKS["sealed_entry_front"]
    seen=flood(g,p,entry)
    actual={q for q in ALL if not any(l[idx(q)] and p[l[idx(q)]] for l in g)}
    cabo.need(set(seen)==DRY==actual and not any(q in seen for q in EXIT_CAP),"stray hall component or exit")
    cabo.need(tuple(seen[q] for q in LANDMARKS.values())==STEPS and
              all(flood(g,p,q).get(entry)==seen[q] for q in LANDMARKS.values()),"landmark route changed")
    cabo.need(LANDMARKS["console_front"] not in flood(g,p,entry,CENTER_STEP)
              and LANDMARKS["inert_round_floor_mark"] in flood(g,p,entry,CENTER_STEP),
              "platform bypassed or service staging obstructed")
    return seen


def previous(p):
    cabo.need(p["geometry_sha256"]==EXT_SHA and p["sealed_caps"]==2 and p["transfers"]==0
              and not p["door_installed"] and not p["interior"] and p["lock_changes"]==0
              and tuple(q[0]-38 for q in sorted(exterior.SHUTTER))==(-1,0,1)
              and tuple(q[0]-15 for q in sorted(EXIT_CAP))==(-1,0,1),
              "exterior or closed three-tile doorway changed")


def pack_and_prove():
    _, prior=exterior.pack_and_prove()
    previous(prior)
    g=geometry()
    blob=cabo.pack({"width":W,"height":H},indoor.SLOT,g)
    m=cabo.loads(blob).attrs
    raw=cabo.table(m["@data"],3,W,H,3)
    cabo.need((m["@width"],m["@height"],m["@tileset_id"])==(W,H,indoor.SLOT)
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs"))
              and raw==tuple(t for layer in g for t in layer),"room round-trip unexpected events or layer change")
    seen=verify([raw[i*W*H:(i+1)*W*H] for i in range(3)],receipt())
    return blob,{"size":[W,H],"palette_slot":indoor.SLOT,"anchor":"Pewter Museum","dry_cells":len(seen),
                 "geometry_sha256":cabo.sha(blob),"exterior_sha256":EXT_SHA,"reference_only":8052,
                 "entry_caps":len(EXIT_CAP),"floor_ring_tiles":len(MARK_RING),"static_props":len(PROPS),
                 "steps_from_entry":{label:seen[q] for label,q in LANDMARKS.items()},
                 "maps_allocated":0,"events":0,"transfers":0,"actors":0,"save_writes":0,
                 "lock_changes":0,"teleport":False,"healing":False,"interior_installed":False}


def schematic():
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="606" height="526">',
       '<rect width="606" height="526" fill="#172627"/>',
       '<text x="15" y="23" fill="#fff" font-size="16" font-family="sans-serif">PALDEA | Research Station 1 interior collision</text>']
    for x,y in sorted(ALL,key=lambda q:(q[1],q[0])):
        q=x,y
        c=("#cb7f4d" if q in EXIT_CAP else "#385a61" if q in MOTIF else "#536265" if q in WALLS
           else "#92a1b4" if q in PLATFORM else "#d6ccae" if q in CENTER_STEP
           else "#7babb9" if q in MARK_RING else "#bdc7be")
        s.append(f'<rect x="{15+18*x}" y="{38+18*y}" width="18" height="18" fill="{c}"/>')
    for name,(x,y) in LANDMARKS.items():
        s.append(f'<circle cx="{24+18*x}" cy="{47+18*y}" r="5" fill="#f4f0dc"><title>{name}</title></circle>')
    s.extend(['<text x="15" y="498" fill="#eef0df" font-size="13" font-family="sans-serif">'
              'Orange: sealed entry | Blue-grey: platform | Teal: inert floor ring</text>',
              '<text x="15" y="518" fill="#d6e9ed" font-size="12" font-family="sans-serif">'
              'No teleporter, healing, lock interaction or installation.</text>','</svg>'])
    return "\n".join(s)+"\n"


class Room(unittest.TestCase):
    def mutate(self,l,q,v,err):
        g=geometry()
        g[l][idx(q)]=v
        with self.assertRaisesRegex(ValueError,err):
            verify(g,receipt())

    def test_round_trip_paths(self):
        a=pack_and_prove()
        self.assertEqual(a,pack_and_prove())
        self.assertEqual((a[1]["dry_cells"],a[1]["steps_from_entry"]["console_front"]),(398,15))
        self.assertFalse(a[1]["interior_installed"])

    def test_closed_door(self):
        self.mutate(1,(15,23),0,"sealed entry")

    def test_closed_rails_prevent_side_bypass(self):
        self.mutate(1,(10,7),0,"platform apron")
        self.mutate(2,(15,9),0,"raised approach")

    def test_console_and_props_are_solid(self):
        self.mutate(1,(15,6),0,"inert furnishing")
        self.mutate(1,(26,12),0,"inert furnishing")

    def test_ring_cannot_become_pit_or_raised_platform(self):
        self.mutate(1,(25,19),WALL,"platform apron")
        self.mutate(0,(25,19),398,"inert flush ring")

    def test_exterior_not_connected_or_changed(self):
        _, old=exterior.pack_and_prove()
        previous(old)
        for fake in ({"lock_changes":1},{"door_installed":True},{"geometry_sha256":"wrong"}):
            with self.assertRaisesRegex(ValueError,"exterior or closed"):
                previous(old|fake)

    def test_verified_anchored_palette_only(self):
        g=geometry()
        with self.assertRaisesRegex(ValueError,"unverified Kanto Museum"):
            verify(g,receipt()|{"anchor_name":"Other room"})

    def test_diagram_is_symbolic(self):
        s=schematic()
        self.assertNotIn("<image",s)
        self.assertIn("No teleporter",s)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,help="new directory for detached artifacts")
    a=p.parse_args()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Room))
    if not r.wasSuccessful() or r.testsRun!=8:
        raise SystemExit(1)
    blob,stats=pack_and_prove()
    if a.out:
        a.out.mkdir(parents=True,exist_ok=False)
        (a.out/"Research-Station-1-Interior-QA.rxdata").write_bytes(blob)
        (a.out/"Research-Station-1-Interior-Collision.svg").write_text(schematic(),encoding="utf-8")
        (a.out/"receipt.json").write_text(json.dumps(stats,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13S_STATION_1_INTERIOR_OK "+json.dumps(stats,sort_keys=True))
