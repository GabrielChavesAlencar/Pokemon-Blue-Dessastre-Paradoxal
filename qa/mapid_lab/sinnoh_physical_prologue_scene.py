"""Bind only audited Verity candidates in memory. No installation or real menu."""
import base64
import hashlib
import json
from pathlib import Path
import sys

from sinnoh_lab_authored_stage import serialize
from sinnoh_physical_prologue_crosswalk import audit_sources, loads, need, walk_component
from build_johto_events import EVENT_CLASSES, command, event_page, ruby
from compile_sinnoh_playable_j04 import passable_point
from sinnoh_physical_prologue_evidence import SHOT, git_blob, load, png_pose
from sinnoh_physical_prologue_terrain import PROOF as TERRAIN_PROOF, run

HEAD = "refs/heads/qa/mapid-sinnoh-physical-prologue-scene"
PROOF = "MAPID_SINNOH_PHYSICAL_SCENE_BOUND_QA_ONLY"
OUTSIDE, INSIDE = 3009, 3005
ROWAN = "SN_NPC_ROWAN_BRIEFCASE"
BALLS = ("SN_BALL_TURTWIG","SN_BALL_CHIMCHAR","SN_BALL_PIPLUP")


def bind(stage, artifact_dir, terrain, auth, *, emit=True, stock_bytes=None):
    need(terrain["marker"]==TERRAIN_PROOF,"wrong terrain proof")
    if artifact_dir is not None:
        earlier=load(artifact_dir/"sinnoh-exact-outdoor-terrain.json")
        need(earlier==json.loads(json.dumps(terrain)),"exact outdoor predecessor disagrees")
    else:
        need(not emit and stock_bytes is not None,"read-only reconstruction only")
    p=audit_sources()
    f=terrain["geometry_fingerprints"]
    def take(rel):
        raw=(stage/rel).read_bytes()
        need(hashlib.sha256(raw).hexdigest()==f[rel],"terrain mutated after verification")
        return loads(raw)
    tiles=take("Data/Tilesets.rxdata")
    worlds={i:take(f"Data/Map{i}.rxdata") for i in (OUTSIDE,INSIDE)}
    initial={i:serialize(m) for i,m in worlds.items()}
    sprites={}
    for key in ("rowan","ball"):
        name, blob, expected_key=SHOT[key]
        if stock_bytes is None:
            image=load(artifact_dir/(key+".json"))
            raw=base64.b64decode("".join(image["content"].split()),validate=True)
            need(image["sha"]==blob and image["size"]==len(raw),"stock pose receipt drift")
        else:
            raw=stock_bytes["Graphics/Characters/"+name]
        prev=auth["sprites"][key]
        need(git_blob(raw)==blob and
             prev["path"]=="Graphics/Characters/"+name and prev["event_contract"]==expected_key and
             prev["sha256"]==hashlib.sha256(raw).hexdigest() and prev["pose"]==png_pose(raw)
             and prev["runtime_render_observed"] is False,"authentic sprite drift")
        sprites[key]=name.removesuffix(".png")

    def warp(lane,*,entry):
        src=lane["outside" if entry else "inside"]
        dest=lane["inside_arrival" if entry else "outside_arrival"]
        need(src[0] in worlds and dest[0] in worlds and src[0]!=dest[0],"invalid lane")
        passable_point(worlds[dest[0]],tiles,*dest[1:])
        q=event_page(warp=tuple(dest),touch=True)
        ops=q.attrs["@list"]
        if entry:
            test=command(111,12,b"defined?(BlueMapIDSinnohPrologueDraft) && BlueMapIDSinnohPrologueDraft.lake_entry_allowed?")
            transfer,ending=ops
            transfer.attrs["@indent"]=1
            transfer.attrs["@parameters"][4]=8
            ending.attrs["@indent"]=1
            q.attrs["@list"]=[test,transfer,ending,command(412),command(0)]
        return src,q

    def add(mid,x,y,name,eid,page):
        m=worlds[mid]
        passable_point(m,tiles,x,y)
        events=m.attrs["@events"]
        need(eid not in events and not any((v.attrs["@x"],v.attrs["@y"])==(x,y) for v in events.values()),
             "event binding overlaps")
        events[eid]=ruby("RPG::Event",id=eid,name=name.encode("ascii"),x=x,y=y,pages=[page])

    for idx,lane in enumerate(p["terrain_frontiers"]["lakefront_action_lanes"],1):
        for entry,n in [(True,"SN_LAKEFRONT_TO_LAKE_"),(False,"SN_LAKE_TO_LAKEFRONT_")]:
            loc,q=warp(lane,entry=entry)
            add(*loc,n+str(idx),idx,q)
    anchors=p["candidate_only_anchors"]
    loc=anchors[ROWAN]
    add(*loc,ROWAN,3,event_page(script="BlueMapIDSinnohPrologueDraft.rowan_contact(@event_id)",sprite=sprites["rowan"]))
    for eid, key in enumerate(BALLS,4):
        loc=anchors[key]
        add(*loc,key,eid,event_page(script=f'BlueMapIDSinnohPrologueDraft.ball_contact("{key}", @event_id)',
                                    sprite=sprites["ball"]))
    # Check actual human approaches with all solid actor tiles blocked, not a
    # walk through Rowan/another Poké Ball. Pick no new event coordinates.
    m=worlds[INSIDE]
    a=m.attrs
    palette=tiles[a["@tileset_id"]].attrs
    blocked={tuple(anchors[k][1:]) for k in (ROWAN,*BALLS)}
    floor=walk_component(a,palette,(44,42),(),forbidden=blocked)
    contacts={}
    for k in (ROWAN,*BALLS):
        _,x,y=anchors[k]
        adjacent=sorted(floor&{(x-1,y),(x+1,y),(x,y-1),(x,y+1)})
        need(bool(adjacent),"isolated action tile "+k)
        contacts[k]={"xy":[x,y],"candidate_adjacent_land":adjacent}
    # Marshal roundtrip the exact constructed event bindings and prove
    # replacing only @events restores the exact baseline contents.
    overlay={}
    for mid,m in worlds.items():
        raw=serialize(m,EVENT_CLASSES); obj=loads(raw)
        need(obj==m,"in-memory map/event marshal changed")
        overlay[mid]=raw
        obj.attrs["@events"]={}
        need(serialize(obj)==initial[mid],"event binding touched other map data")
    rows={i:len(m.attrs["@events"]) for i,m in worlds.items()}
    need(rows=={OUTSIDE:2,INSIDE:6},"incomplete actor/warp topology")
    result={"marker":PROOF,"scope":"detached_scene_only","before":f,
            "after_map_digests":{i:hashlib.sha256(raw).hexdigest() for i,raw in overlay.items()},
            "contacts":contacts,"candidate_action_objects":3,"visible_pose_from_pinned_bytes":sprites,
            "candidate_arrival_lanes":2,"candidate_return_lanes":2,
            "launch_approval":False,"native_events_verified":0,"s13_physical_witness":False,
            "scene_delivered_to_game":False,"starter_menu_provider":False,"grants":0}
    if not emit:
        return result,overlay
    with (artifact_dir.parent/"sinnoh-physical-scene-only.json").open("x",encoding="utf8") as out:
        json.dump(result,out,indent=2,sort_keys=True);out.write("\n")
    print(PROOF,"objects=3 rowan=1 paired_lanes=2 callbacks_native=0 s13=closed grants=0 installed=0")


if __name__=="__main__":
    run(Path(sys.argv[1]),expected_ref=HEAD,after_audit=bind)
