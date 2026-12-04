"""Galar B02a: exact sealed frontier and source-order contract, no runtime."""
import json
from hashlib import sha256
from pathlib import Path
import struct

import galar_postwick_pilot as p
import galar_route02 as r2
import galar_wedgehurst as w

MARKER="MAPID_GALAR_B02A_WEDGEHURST_R02_FRONTIER_CLOSED_OK"
IDS=(7001,7012)
PLAN=p.HERE/"galar_b02a_wedgehurst_route02_frontier.json"
CANDIDATE=(7001,"N",19,7012,"S",8)
ENDPOINTS={
    7001:{"approach":[19,1],"sealed_cap":[19,0],"terrain_tile":809,"facing":"north"},
    7012:{"approach":[8,40],"sealed_cap":[8,41],"terrain_tile":808,"facing":"south"},
}
SOURCE_KEYS=("galar_first_partner_scene","sonia_lab_pokedex","center_orientation_resolved")
CENTER_CHOICES=("tutorial_shown","tutorial_declined")


def check_plan(doc):
    p.check(doc["schema"]=="blue-mapid-galar-wedgehurst-r02-frontier-inactive-v1" and
            doc["scope"]=="source_order_and_sealed_terrain_only" and
            tuple(doc["candidate_seam"])==CANDIDATE and
            {int(k):v for k,v in doc["endpoints"].items()}==ENDPOINTS and
            tuple(doc["observed_campaign_order"])==SOURCE_KEYS and
            tuple(doc["center_tutorial_choice"])==CENTER_CHOICES and
            doc["canonical_route_ids"]==[7011,7001,7012] and doc["downstream_lab_candidate_id"]==7024 and
            doc["runtime_provider"] is doc["live_connection"] is doc["mount_ready"] is False and
            doc["records_verified_live"]==0, "frontier or source-order policy changed")


def model_source_order(transcript):
    """Model the source sequence only; never authorize a port or advance state.

    Record names are staged work items, not flags in saves or NPC receipts.
    Bad IDs, replay, out-of-order, pre-owned Dex, traveler and endosso may
    not substitute a story event. A transcript can never enable a feature.
    """
    expected=((SOURCE_KEYS[0],7000,"partner_received"),
              (SOURCE_KEYS[1],7024,"pokedex_received"),)
    if not isinstance(transcript,(tuple,list)) or any(
        not isinstance(x,(tuple,list)) or len(x)!=3 or type(x[1]) is not int or
        not isinstance(x[0],str) or not isinstance(x[2],str) for x in transcript):
        return "noncanonical_closed"
    events=tuple(tuple(x) for x in transcript)
    correct_prefix=tuple(events[:min(len(events),2)])==expected[:min(len(events),2)]
    if not correct_prefix or len(events)>3:
        return "noncanonical_closed"
    if len(events)<3:
        return "source_predecessor_missing_closed"
    last=events[-1]
    if last not in {(SOURCE_KEYS[2],7001,c) for c in CENTER_CHOICES}:
        return "noncanonical_closed"
    return "source_order_matches_but_no_native_receipts_closed"


def layout_cells(wedgehurst,route2):
    a=w.geometry(wedgehurst)
    b=r2.geometry(route2)
    return {7001:(a[0],a[1],a[2],a[3],a[6]),
            7012:(*r2.SIZE,b[0],b[1]["P"]|b[1]["Q"]|b[1]["H"],b[1]["B"]|b[1]["M"]|b[1]["F"]|b[1]["W"])}


def check_sealed(doc,wedgehurst,route2,base,pal=None):
    check_plan(doc)
    p.check(set(base)==set(IDS),"owned endpoints only; no other map may be requested")
    cells=layout_cells(wedgehurst,route2)
    outcomes={}
    for mid,info in ENDPOINTS.items():
        w,h,tiles,path,blocked=cells[mid]
        raw=base[mid]
        decoded=p.loads(raw)
        attrs=decoded.attrs
        slot=attrs["@tileset_id"]
        p.check(decoded.name=="RPG::Map" and type(slot) is int and slot>0 and
                raw==p.map_bytes(w,h,tiles,slot) and attrs["@events"]=={} and attrs["@encounter_list"]==[],
                "not exact sealed authored geometry")
        cap=tuple(info["sealed_cap"]); lane=tuple(info["approach"])
        x,y=cap
        to_y=0 if info["facing"]=="north" else h-1
        inner_y=1 if to_y==0 else h-2
        offset=CANDIDATE[2] if mid==7001 else CANDIDATE[5]
        area=w*h
        pos=y*w+x
        p.check(x==offset and y==to_y and lane==(offset,inner_y) and lane in path and
                all((cx,to_y) in blocked for cx in range(w)) and cap in blocked and
                tiles[pos]==info["terrain_tile"] and tiles[pos+area]==tiles[pos+2*area]==0,
                "not a single clear approach to a fully sealed native edge")
        if pal is not None:
            p.check(slot==pal["@id"],"wrong atlas slot in the native-grid candidate")
            _,passes=p.table_values(pal["@passages"])
            dry=p.dry_cells(w,h,tiles,passes)
            p.check(lane in dry and cap not in dry and all((cx,to_y) not in dry for cx in range(w)),
                    "real Kanto passage differs")
        outcomes[mid]={"sealed_map_sha256":sha256(raw).hexdigest(),"edge_cells_sealed":w,
                       "source_cap":list(cap),"approach":list(lane),"slots_verified":pal is not None}
    p.check(p.loads(base[7001]).attrs["@tileset_id"]==p.loads(base[7012]).attrs["@tileset_id"],
            "different atlas for the adjoining source endpoints")
    return {"marker":MARKER,"physical_closure_model_only":True,"endpoints":outcomes,
            "candidate_seam":list(CANDIDATE),"galar_route2_is_not_adjacent_to_route1":True,
            "open_edges":0,"event_or_map_files_written":0,"runtime_provider":False,
            "native_playtest":False,"can_install":False}


def authentic_source_inputs(doc,wedgehurst,route2,atlas,pal,pid):
    # Review-only path for an already authorized real Kanto source.
    name=pal["@tileset_name"].decode("ascii")
    p.check(name in p.SHEET_NAMES and pal["@id"]==pid and len(atlas)==p.PNG_SIZE
            and sha256(atlas).hexdigest()==p.PNG_SHA and atlas[12:16]==b"IHDR"
            and struct.unpack_from(">II",atlas,16)==(256,16064)
            and all(sha256(pal[k].data).hexdigest()==v for k,v in p.TABLE_SHA.items()),
            "Kanto donor identity changed")
    a=w.geometry(wedgehurst)
    one=p.map_bytes(a[0],a[1],a[2],pid)
    two,_=r2.frozen_map(route2,atlas,pal,pid)
    return check_sealed(doc,wedgehurst,route2,{7001:one,7012:two},pal=pal)


def main():
    d=json.loads(PLAN.read_bytes())
    wd=json.loads((p.HERE/"galar_wedgehurst_layout.json").read_bytes())
    rt=json.loads((p.HERE/"galar_route02_layout.json").read_bytes())
    r2.validate_ids(*(json.loads((p.HERE/k).read_bytes())
                      for k in ("extended_registry.json","galar_lab_candidate.json")))
    f=layout_cells(wd,rt)
    # Static serializer and geometry, not installed MapInfos or donor bytes.
    proof=check_sealed(d,wd,rt,{i:p.map_bytes(x[0],x[1],x[2],1) for i,x in f.items()})
    print(json.dumps(proof,sort_keys=True))
    print(MARKER,"maps=2 sealed_edge_cells=90 candidates=1 active_connections=0 native=0 installed=0")


if __name__=="__main__":
    main()
