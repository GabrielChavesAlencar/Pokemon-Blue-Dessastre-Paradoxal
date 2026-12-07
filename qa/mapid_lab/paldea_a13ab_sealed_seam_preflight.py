"""Read-only A13ab alignment preflight. Virtual path checks never emit a joined map."""
from collections import deque
from dataclasses import dataclass, replace
import argparse
import json
from pathlib import Path
import unittest

import paldea_a13aa_crystal_boulder_descent as ramp

upper,lower,cabo,art=ramp.upper,ramp.lower,ramp.cabo,ramp.art
SHA={
    "A13y":"e5ef767aeb507f88bebd96495b88b6d58be676b6269f97ae7425e92249314f23",
    "A13aa":"aeb88b2c9a254f7849bac451b528141603d5c690174e7f23efb7786326106028",
    "A13z":"ff6b8744fa4ae4c33675cd7ebc3aa81a99a614b2b24508d9fd5dfb68a16fd4df",
}
DIRECTIONS=((1,0),(-1,0),(0,1),(0,-1))


@dataclass(frozen=True)
class Room:
    name: str
    width: int
    height: int
    dry: frozenset
    caps: frozenset


def read_room(k,blob,receipt):
    cabo.need(k in SHA and receipt.get("geometry_sha256")==SHA[k]==cabo.sha(blob),
              "wrong committed RXDATA preimage or receipt")
    cabo.need(receipt.get("sealed_caps")==2 and receipt.get("installed") is False
              and not any(receipt.get(v) for v in ("events","map_allocations","connections")),
              "source receipt is active or not detached")
    r=upper.palette()
    p={int(k):v for k,v in r["passage"].items()}
    cabo.need(r["palette_id"]==1 and r["table_sha256"]==cabo.TABLE_HASHES and p[art.CAP]==15,
              "not the certified Kanto cap")
    m=cabo.loads(blob).attrs
    w,h=m["@width"],m["@height"]
    n=w*h
    cabo.need([w,h]==receipt["size"] and m["@tileset_id"]==1
              and not any(m[k] for k in ("@events","@encounter_list","@autoplay_bgm","@autoplay_bgs")),
              "decoded RXDATA contained active data")
    raw=cabo.table(m["@data"],3,w,h,3)
    dry=set()
    caps=set()
    for i in range(n):
        cell=(i%w,i//w)
        tiles=raw[i],raw[i+n],raw[i+2*n]
        cabo.need(all(not t or p.get(t) in (0,15) for t in tiles),"unknown directional collision")
        if all(not t or p[t]==0 for t in tiles):
            dry.add(cell)
        if tiles[1]==art.CAP:
            caps.add(cell)
    cabo.need(dry.isdisjoint(caps) and len(dry)==receipt["dry_cells"]
              and all(0<x<w-1 and 0<y<h-1 for x,y in dry),"source exterior is traversable")
    return Room(k,w,h,frozenset(dry),frozenset(caps))


def face(room,side):
    cabo.need(side in ("north","south"),"unverified rotation or other border")
    y=0 if side=="north" else room.height-1
    cy=y+(1 if side=="north" else -1)
    cap=sorted(q for q in room.caps if q[1]==y)
    cabo.need(len(cap)==3 and [q[0]-cap[0][0] for q in cap]==[0,1,2]
              and all(0<x<room.width-1 and (x,cy) in room.dry for x,_ in cap),
              "sealed face lacks three continuous dry landings")
    return cap


def suggest(a,b):
    out,b_in=face(a,"north"),face(b,"south")
    dx=out[0][0]-b_in[0][0]
    dy=-b.height
    cabo.need(all((x,y-1)==(u+dx,v+dy) for (x,y),(u,v) in zip(out,b_in)),
              "cannot place cap edges without overlap")
    return {"from":a.name,"to":b.name,"offset_of_second":[dx,dy],
            "candidate_lanes":[[list(x),list(y)] for x,y in zip(out,b_in)],
            "authored_translation_only":True,"live":False}


def shift(point,offset):
    return point[0]+offset[0],point[1]+offset[1]


def assemble_dry_proof(a,b,c):
    # These sets are proof nodes, not maps or edits. A virtual lane costs the two caps and the interior step.
    j,k=suggest(a,b),suggest(b,c)
    offsets=[(0,0),tuple(j["offset_of_second"]),shift(k["offset_of_second"],j["offset_of_second"])]
    rooms=(a,b,c)
    dry=[{shift(q,o) for q in r.dry} for r,o in zip(rooms,offsets)]
    dry_only=set().union(*dry)
    caps=[{shift(q,o) for q in r.caps} for r,o in zip(rooms,offsets)]
    virtual=[]
    for i,join in enumerate((j,k)):
        virtual.append({shift(lane[side],offsets[i+side]) for lane in join["candidate_lanes"] for side in (0,1)})
    reach=dry_only|set().union(*virtual)
    all_caps=set().union(*caps)
    cabo.need(sum(map(len,dry))==len(dry_only) and all_caps.isdisjoint(dry_only)
              and sum(map(len,virtual))==12 and virtual[0].isdisjoint(virtual[1]),
              "overlapping rooms or ghost lanes")
    marks={
        "entry":upper.MARKS["entry_inner"],
        "boulder_left":shift(ramp.MARKS["boulder_left"],offsets[1]),
        "boulder_right":shift(ramp.MARKS["boulder_right"],offsets[1]),
        "gem":shift(ramp.MARKS["gem_beside_pillar"],offsets[1]),
        "last_tunnel":shift(lower.MARKS["tunnel_neck"],offsets[2]),
        "closed_shutter":shift(lower.MARKS["before_closed_shutter"],offsets[2]),
    }
    a_pos,end=marks["entry"],marks["closed_shutter"]

    def walk(start,nodes,cut=frozenset()):
        d={start:0}
        todo=deque((start,))
        cabo.need(start in nodes and start not in cut,"bad preflight landmark")
        while todo:
            x,y=todo.popleft()
            for dx,dy in DIRECTIONS:
                q=(x+dx,y+dy)
                if q in nodes and q not in d and q not in cut:
                    d[q]=d[(x,y)]+1
                    todo.append(q)
        return d

    # The real source maps, simply translated, still form exactly three disconnected components.
    for uv in dry:
        cabo.need(set(walk(min(uv),dry_only))==uv,"sources already joined or one component changed")
    d=walk(a_pos,reach)
    back=walk(end,reach)
    cabo.need(set(d)==reach and back[a_pos]==d[end]
              and not set(d)&(all_caps-set().union(*virtual)),"candidate breaks route or opens an unrelated cap")
    left={shift(q,offsets[1]) for q in ramp.LEFT}
    right={shift(q,offsets[1]) for q in ramp.RIGHT}
    tracks=[walk(a_pos,reach,cut).get(end) for cut in (right,left)]
    cabo.need(all(isinstance(v,int) for v in tracks)
              and end not in walk(a_pos,reach,left|right)
              and all(end not in walk(a_pos,reach,group) for group in virtual),"unexpected bypass or missing lane")
    cabo.need(max(d[marks[m]] for m in ("boulder_left","boulder_right")) < d[marks["gem"]]
              < d[marks["last_tunnel"]] < d[end],"candidate landmark ordering failed")
    return {"joins":[j,k],"components_still_sealed":3,"dry_total":len(dry_only),
            "virtual_only_cap_nodes":sum(map(len,virtual)),"unrelated_caps_stay_closed":len(all_caps-reach),
            "virtual_distance_each_way":d[end],"virtual_route_only_left_then_only_right":tracks,
            "virtual_landmark_distances":{i:d[q] for i,q in marks.items()},
            "generated_joined_maps":0,"source_maps_written":0,"live_connections":0,"map_allocations":0,
            "original_3d_alignment_proven":False,"native_tested":False,"installed":False}


def models():
    return [read_room(k,*f()) for k,f in (("A13y",upper.pack_and_prove),("A13aa",ramp.build),("A13z",lower.artifact))]


def proof():
    a,b,c=models()
    return assemble_dry_proof(a,b,c)|{"exact_source_preimages":SHA,"station_4_reference_only":8055}


class SeamPreflight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a,cls.b,cls.c=models()

    def test_two_pure_three_to_three_translations(self):
        p=assemble_dry_proof(self.a,self.b,self.c)
        self.assertEqual([r["offset_of_second"] for r in p["joins"]],[[22,-48],[42,-45]])
        self.assertEqual([len(r["candidate_lanes"]) for r in p["joins"]],[3,3])

    def test_keeps_actual_topology_and_closes_unrelated_faces(self):
        r=assemble_dry_proof(self.a,self.b,self.c)
        self.assertEqual((r["components_still_sealed"],r["dry_total"],r["unrelated_caps_stay_closed"]),(3,1955,7))
        self.assertGreater(r["virtual_distance_each_way"],180)
        self.assertEqual(len(r["virtual_route_only_left_then_only_right"]),2)
        self.assertEqual((r["source_maps_written"],r["live_connections"],r["map_allocations"]),(0,0,0))

    def test_reject_unsupported_width(self):
        b=replace(self.b,caps=self.b.caps-{(20,47)})
        with self.assertRaisesRegex(ValueError,"continuous dry landings"):
            suggest(self.a,b)

    def test_reject_cap_with_blocked_inner_landing(self):
        c=replace(self.c,dry=self.c.dry-{(10,43)})
        with self.assertRaisesRegex(ValueError,"continuous dry landings"):
            suggest(self.b,c)

    def test_reject_wrong_relative_end(self):
        with self.assertRaisesRegex(ValueError,"continuous dry landings"):
            suggest(self.c,self.b)

    def test_reject_stale_bytes_or_unsafe_receipt(self):
        b,r=ramp.build()
        with self.assertRaisesRegex(ValueError,"RXDATA preimage"):
            read_room("A13aa",b+b"x",r)
        with self.assertRaisesRegex(ValueError,"source receipt is active"):
            read_room("A13aa",b,r|{"connections":1})

    def test_no_native_or_original_geometry_claim(self):
        p=proof()
        self.assertFalse(p["original_3d_alignment_proven"])
        self.assertFalse(p["native_tested"])
        self.assertFalse(p["installed"])
        self.assertEqual(p["generated_joined_maps"],0)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path)
    opts=cli.parse_args()
    t=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(SeamPreflight))
    if not t.wasSuccessful() or t.testsRun!=7:
        raise SystemExit(1)
    r=proof()
    if opts.out:
        opts.out.mkdir(parents=True,exist_ok=False)
        (opts.out/"paldea-a13ab-read-only-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print("PALDEA_A13AB_SEALED_SEAM_PREFLIGHT_OK "+json.dumps(r,sort_keys=True))
