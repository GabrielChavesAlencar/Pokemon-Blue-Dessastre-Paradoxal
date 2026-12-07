"""B08r stage a physically traversable public street/forecourt span in memory.

Original footage https://www.youtube.com/watch?v=MyNoXbejP3c and direct capture
https://cdn.mos.cms.futurecdn.net/VgPXZBnU7tYoAMY8tSm9wQ.png show the public bridge
and stadium stairs. The original route guide corroborates reaching the bridge
from the north end of the residential street. This is not the cutscene-gated
Finals tunnel or a rear entrance. Inspired by the static B01c border proof, not
a transplant: no MapConnections record or MapInfos entry is written because
7010/7036 are named-area references rather than approved IDs for these shards.
"""
from collections import deque
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import unittest

import galar_b08c_wyndon_stadium_forecourt as stadium
import galar_b08k_wyndon_finals_checkin as finals
import galar_b08n_wyndon_pitch as pitch
import galar_b08o_wyndon_finals_locker as locker
import galar_b08q_wyndon_east_park as east
import galar_b07a_spikemuth_dry_alley as model
from galar_postwick_pilot import check, loads, map_bytes, table_values
from galar_route05 import read

PARK_SHA="2e105ec966719549370a5a2015904d9bfda05fae0cd7e03ea21f0b4f398db6de"
STADIUM_SHA="088187fc649e8e90d0a07d52c8d6db7670db7a21a5bed458325d8775e87a9826"
LOCKER_SHA="4a65131a6bdf497485984bf2d3fe90eff02400e4af9ce98dbcc029f06dcd79bc"
NATIVE_ROSTER_BLOB="f21b99ab6f7e1a74ac30e3d95e4da5cc5c04d9ed"
LOCKED={"east_residential":(east.CAP["south_plaza"],east.CAP["second_house_facade"]),
        "stadium_forecourt":(stadium.CAP["stadium"],stadium.CAP["north_center"])}
SCOPES=("east_residential","stadium_forecourt")
SIZES=(east.SIZE,stadium.SIZE)
PALETTES=(east.ROLES,stadium.ROLES)
EXPECTED=(
    (SCOPES[0],"N",east.CAP["stadium_street"],east.MARK["stadium_street"],(23,29),1),
    (SCOPES[1],"S",stadium.CAP["city_boulevard"],stadium.MARK["city_boulevard"],(31,37),47),
)
DIR=((1,0),(-1,0),(0,1),(0,-1))


def spec(doc):
    top={"schema","scope","enabled","named_area_refs","native_ids","x_delta","role","ends","never_open","source"}
    check(set(doc)==top and doc["schema"]=="blue-galar-wyndon-public-seam-v1" and
          doc["scope"]=="source_only_memory_never_mount" and doc["enabled"] is False and
          doc["native_ids"] is None and doc["named_area_refs"]==[7010,7036] and doc["role"]=="P",
          "detached public seam cannot be activated or allocate IDs")
    check(doc["never_open"]==["south_plaza","second_house_facade","stadium_door","north_center",
                               "finals_locker","arena_tunnel"],"unexpected indoor or public cap")
    check(doc["source"]=="https://cdn.mos.cms.futurecdn.net/VgPXZBnU7tYoAMY8tSm9wQ.png" and
          type(doc["x_delta"]) is int and doc["x_delta"]==8,"wrong authenticated route or dry lateral offset")
    check(len(doc["ends"])==2,"both physical border endpoints are required")
    for n,e in enumerate(doc["ends"]):
        check(set(e)=={"section","edge","cap","stance","span","inward_row"} and
              (e["section"],e["edge"],tuple(e["cap"]),tuple(e["stance"]),tuple(e["span"]),e["inward_row"])==EXPECTED[n],
              "only exact aligned seven public tiles are proposed")
    return doc


def sealed_inside(p):
    finals.verify_precincts()
    a=pitch.compile_pitch(pitch.layout(),p,pitch.previous())
    b=locker.inspect_room(locker.layout(),locker.indoor.role_observation(),a,pitch.layout())
    roster=Path(__file__).with_name("galar_b08m_nessa_story_payload.pbs.txt").read_bytes()
    tag=hashlib.sha1(f"blob {len(roster)}\0".encode("ascii")+roster).hexdigest()
    check(b["map_sha256"]==LOCKER_SHA and not b["pitch_link"] and not a["story_trainer_bound"] and
          b["closed_caps"]==2 and a["tunnel_caps"]==1 and tag==NATIVE_ROSTER_BLOB,
          "locker, field and Nessa candidate must remain unchanged and inactive")


def pack(fields,s,roles):
    w,h=s
    flat=[roles[fields[x,y]][0] for y in range(h) for x in range(w)]+[0]*(2*w*h)
    return map_bytes(w,h,flat,1)


def project(rows,s,roles,endpoint):
    f,d,_=model.render(rows,s,roles,1)
    name=endpoint["section"]
    w,h=s
    original=pack(f,s,roles)
    cx,cy=endpoint["cap"]
    b=range(endpoint["span"][0],endpoint["span"][1]+1)
    check(cy in (0,h-1) and all(
        f[x,cy]=="B" and (x,endpoint["inward_row"]) in d for x in b),
          "sealed edge tile or dry inward row is not authentic")
    new=dict(f)
    for x in b:
        new[x,cy]="P"
    candidate=pack(new,s,roles)
    a1,a2=(loads(x).attrs for x in (original,candidate))
    tables=[table_values(a["@data"]) for a in (a1,a2)]
    check(all(v[0]==(3,w,h,3) for v in tables) and
          {i for i,(a,b) in enumerate(zip(tables[0][1],tables[1][1],strict=True)) if a!=b}==
          {cy*w+x for x in b} and all(
              a["@events"]=={} and a["@encounter_list"]==[] and not a["@autoplay_bgm"] and not a["@autoplay_bgs"]
              for a in (a1,a2)),"candidate may modify exactly seven ground layer cells, not events")
    dry=d|{(x,cy) for x in b}
    check(all(v not in dry and new[v]==f[v] for v in LOCKED[name]) and
          {t for t in dry if t[0] in (0,w-1) or t[1] in (0,h-1)}=={(x,cy) for x in b},
          "an unreviewed edge or indoor door opened")
    return dry,original,candidate


def route(a,b,floors,pairs):
    q=deque([(a,0)])
    visited={a}
    while q:
        (n,x,y),d=q.popleft()
        if (n,x,y)==b:
            return d
        to=[(n,x+dx,y+dy) for dx,dy in DIR if (x+dx,y+dy) in floors[n]]
        if (n,x,y) in pairs:
            to.append(pairs[n,x,y])
        for p in to:
            if p not in visited:
                visited.add(p)
                q.append((p,d+1))
    return None


def certify(doc,p):
    doc=spec(doc)
    east.reservations(read("extended_registry.json"),read("galar_lab_candidate.json"))
    anchored_park=east.compile_park(east.layout(),p,east.neighbors(p))
    anchored_stadium=stadium.compile_forecourt(stadium.layout(),p,stadium.prior(p))
    check((anchored_park["map_sha256"],anchored_stadium["map_sha256"])==(PARK_SHA,STADIUM_SHA),
          "park or forecourt is not the exact original sealed variant")
    sealed_inside(p)
    # P = ordinary dry Kanto paving in both rooms, same verified slot.
    check(PALETTES[0]["P"]==PALETTES[1]["P"]==(484,0,0) and p["roles"]["484"]==[0,0,0],
          "unproven seam pavement")
    side=[project(r,s,roles,e) for r,s,roles,e in zip(
        (east.layout(),stadium.layout()),SIZES,PALETTES,doc["ends"],strict=True)]
    floors=[v[0] for v in side]
    dig=lambda x: hashlib.sha256(x).hexdigest()
    check(tuple(dig(v[1]) for v in side)==(PARK_SHA,STADIUM_SHA),"input map bytes changed")
    north_y,south_y=doc["ends"][0]["cap"][1],doc["ends"][1]["cap"][1]
    pairs={}
    for x in range(23,30):
        a,b=(0,x,north_y),(1,x+doc["x_delta"],south_y)
        a0,b0=(0,x,north_y+1),(1,b[1],south_y-1)
        check(a[1:] in floors[0] and b[1:] in floors[1],"unequal matched span")
        pairs[a],pairs[b]=b,a
        check(route(a0,b0,floors,{a:b,b:a})==3==route(b0,a0,floors,{a:b,b:a}),
              "each lane must independently support exact reciprocal walk")
    start=(0,*east.MARK["south_plaza"])
    dest=(1,*stadium.MARK["stadium"])
    check(route(start,dest,floors,{}) is None,"closed originals already have a seam")
    out,back=route(start,dest,floors,pairs),route(dest,start,floors,pairs)
    check(out==back and out>0,"public approach not reversible")
    # The bridge remains required even with both prospective borders open.
    check(route(start,dest,[floors[0],floors[1]-stadium.DECK],pairs) is None,
          "seam creates a bridge bypass")
    check(all(route(start,(n,*cap),floors,pairs) is None
              for n,scope in enumerate(SCOPES) for cap in LOCKED[scope]),"wrong second destination")
    return {"marker":"MAPID_GALAR_B08R_WYNDON_PUBLIC_SEAM_PROPOSAL_OK",
            "candidate_columns_each_side":7,"source_shift_x":8,"in_memory_modified_ground_tiles":14,
            "sealed_original_sha256":[PARK_SHA,STADIUM_SHA],
            "candidate_map_sha256":[dig(s[2]) for s in side],
            "dry_walk_plaza_stance_to_stadium_stair_approach_each_way":out,
            "untouched_locker_pitch_and_nessa":True,"must_cross_bridge":True,
            "named_area_refs":[7010,7036],"native_port_ids":None,"active_connections":0,
            "events":0,"transfers":0,"new_ids":0,"installer":False,"native":False,"files_written":0}


class Contract(unittest.TestCase):
    def setUp(self):
        self.doc=read("galar_b08r_wyndon_league_public_seam.json")
        self.p=read("galar_route05_source_roles.json")

    def test_portal_candidate_does_not_activate(self):
        r=certify(self.doc,self.p)
        self.assertEqual((r["active_connections"],r["files_written"],r["in_memory_modified_ground_tiles"]),(0,0,14))
        self.assertTrue(r["untouched_locker_pitch_and_nessa"] and r["must_cross_bridge"])
        self.assertIsNone(r["native_port_ids"])

    def test_reject_reference_ids_as_runtime_ports_or_use_in_product(self):
        for v in ({"native_ids":[7010,7036]},{"enabled":True}):
            with self.assertRaisesRegex(ValueError,"cannot be activated"):
                spec({**self.doc,**v})

    def test_reject_asymmetric_widening(self):
        for change in ({"span":[22,29]},{"edge":"E"},{"inward_row":2}):
            d=deepcopy(self.doc)
            d["ends"][0].update(change)
            with self.assertRaisesRegex(ValueError,"seven public tiles"):
                spec(d)
        with self.assertRaisesRegex(ValueError,"lateral offset"):
            spec({**self.doc,"x_delta":7})

    def test_reject_source_cap_or_ground_drift(self):
        r=east.layout()
        east.change(r,(23,1),"B")
        with self.assertRaisesRegex(ValueError,"dry inward row"):
            project(r,east.SIZE,east.ROLES,self.doc["ends"][0])

    def test_reject_real_stadium_door_axis(self):
        d=deepcopy(self.doc)
        d["ends"][1].update({"cap":[36,4],"stance":[36,5]})
        with self.assertRaisesRegex(ValueError,"seven public tiles"):
            spec(d)


if __name__=="__main__":
    case=Contract()
    case.setUp()
    print(json.dumps(certify(case.doc,case.p),sort_keys=True))
    unittest.main(verbosity=2)
