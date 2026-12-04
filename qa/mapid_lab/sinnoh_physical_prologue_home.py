"""Proof-only SR04 home threshold candidate source coordinates from exact bytes."""
import ast
import base64
from collections import deque
import hashlib
import json
from pathlib import Path
import sys

from sinnoh_physical_prologue_crosswalk import ROOT, audit_sources, loads, need, walk_component
from sinnoh_physical_prologue_evidence import SHOT,git_blob,load,png_pose
from build_johto_events import EVENT_CLASSES,event_page,ruby
from sinnoh_lab_authored_stage import serialize
from sinnoh_physical_prologue_terrain import run

HEAD = "refs/heads/qa/mapid-sinnoh-physical-prologue-home"
PROOF = "MAPID_SINNOH_PHYSICAL_HOME_THRESHOLD_QA_ONLY"
PAIRS = (("SN_BEDROOM_TO_1F","SN_1F_TO_BEDROOM"),
         ("SN_1F_TO_TWINLEAF","SN_TOWN_TO_HOME"),
         ("SN_TOWN_TO_BARRY_HOME","SN_BARRY_HOME_TO_TOWN"))
ACTORS = ("SN_NPC_MOTHER","SN_NPC_BARRY_INTRO")
WAYPOINT = {"SN_TOWN_TO_ROUTE201"}
ID_SET = {3000,3001,3002,3003}


def bind_home(stage, report_dir, check, auth, *, stock_bytes=None):
    sprite_keys={"SN_NPC_MOTHER":"mother","SN_NPC_BARRY_INTRO":"barry"}
    world={}
    before={}
    for mid in sorted(ID_SET):
        raw=(stage/f"Data/Map{mid}.rxdata").read_bytes()
        need(hashlib.sha256(raw).hexdigest()==auth["geometry_fingerprints"][f"Data/Map{mid}.rxdata"],"home altered")
        world[mid]=loads(raw)
        before[mid]=serialize(world[mid])
    for key,row in sorted(check["rows"].items()):
        mid=row["map"]
        m=world[mid]
        x,y=row["xy"]
        events=m.attrs["@events"]
        eid=len(events)+1
        controls=check["landings"].get(key)
        if controls:
            dest=controls["arrival"]
            need(dest[0] in ID_SET and dest[0]!=mid,"house may not add any external transfer")
            page=event_page(warp=tuple(dest),touch=True)
        else:
            art=sprite_keys[key]
            name,blob,expected=SHOT[art]
            if stock_bytes is None:
                png=load(report_dir/(art+".json"))
                raw=base64.b64decode("".join(png["content"].split()),validate=True)
                need(png["sha"]==blob and png["size"]==len(raw),"stock pose receipt drift")
            else:
                raw=stock_bytes["Graphics/Characters/"+name]
            att=auth["sprites"][art]
            need(key==expected and git_blob(raw)==blob
                 and att["path"]=="Graphics/Characters/"+name and att["event_contract"]==key
                 and att["sha256"]==hashlib.sha256(raw).hexdigest() and att["pose"]==png_pose(raw),
                 "unverified house/Barry sprite")
            # Draft actor intentionally displays no dialogue, sets no witness, and advances nothing.
            script=f'BlueMapIDSinnohPrologueHomeDraft.contact("{key}", @event_id)'
            page=event_page(script=script,sprite=name.removesuffix(".png"))
        events[eid]=ruby("RPG::Event",id=eid,name=key.encode("ascii"),x=x,y=y,pages=[page])
        row["detached_event_id"]=eid
    overlay={}
    raw_overlay={}
    for mid,m in world.items():
        raw=serialize(m,EVENT_CLASSES)
        verify=loads(raw)
        need(verify==m,"home candidate event marshal changed")
        verify.attrs["@events"]={}
        need(serialize(verify)==before[mid],"composing house changed terrain or unrelated data")
        overlay[mid]=hashlib.sha256(raw).hexdigest()
        raw_overlay[mid]=raw
    need(sum(len(m.attrs["@events"]) for m in world.values())==8, "home scene only")
    return overlay,raw_overlay


def safe_path(clear,src,dest):
    goal={tuple(v) for v in dest}
    previous={src:None}
    q=deque([src] if src in clear else [])
    while q:
        cur=q.popleft()
        if cur in goal:
            path=[]
            while cur is not None:
                path.append(cur)
                cur=previous[cur]
            return path[::-1]
        x,y=cur
        for xy in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if xy not in previous and xy in clear:
                previous[xy]=cur
                q.append(xy)
    return []


def check_and_report(stage, report_dir, terrain, auth, *, emit=True, stock_bytes=None):
    need(terrain["geometry_fingerprints"]==auth["geometry_fingerprints"],"SR04 hash set drift")
    p=audit_sources()
    source=(ROOT/"scripts/regions/install_sinnoh_experimental_windows.py").read_bytes()
    node=next(x for x in ast.parse(source).body if isinstance(x,ast.FunctionDef) and x.name=="choose_point")
    # Extract just the pinned pure ranking. Do not import/run the installer.
    need(ast.unparse(node)=="def choose_point(reachable, anchor, used):\n"
         "    choices = reachable - set(used)\n"
         "    if not choices:\n"
         "        fail('NO_FREE_EVENT_POSITION')\n"
         "    return min(choices, key=lambda p: (abs(p[0] - anchor[0]) + abs(p[1] - anchor[1]), abs(p[1] - anchor[1]), p[1], p[0]))",
         "private source ranking has changed")
    def choose_point(component,anchor,occupied):
        options=component-set(occupied)
        need(options,"no free point by verified source rank")
        return min(options,key=lambda q:(abs(q[0]-anchor[0])+abs(q[1]-anchor[1]),abs(q[1]-anchor[1]),q[1],q[0]))
    def take(rel):
        data=(stage/rel).read_bytes()
        need(hashlib.sha256(data).hexdigest()==terrain["geometry_fingerprints"][rel],"SR04 terrain drift")
        return loads(data)
    def fail_coordinate(mid,key,xy):
        raise ValueError(f"SR04 MapID {mid} {key} exact tile {xy} is blocked or detached; no relocation made")
    tiles=take("Data/Tilesets.rxdata")
    assets={}
    check={"rows":{},"landings":{}}
    keys={*ACTORS,*WAYPOINT,*(k for pair in PAIRS for k in pair)}
    anchors={k:tuple(p["candidate_only_anchors"][k]) for k in keys}
    authored=0
    for mid in ID_SET:
        m=take(f"Data/Map{mid}.rxdata").attrs
        need(m["@events"]=={},"not a pre-event map")
        pal=tiles[m["@tileset_id"]].attrs
        template_seed=(18,18) if mid==3002 else (m["@width"]//2,m["@height"]-2)
        full=walk_component(m,pal,template_seed,())
        nodes={k:(x,y) for k,(i,x,y) in anchors.items() if i==mid}
        for k,xy in sorted(nodes.items()):
            if xy not in full:
                fail_coordinate(mid,k,xy)
        occupied={xy for k,xy in nodes.items() if k not in WAYPOINT}
        actors={xy for k,xy in nodes.items() if k in ACTORS}
        need(len(occupied)==len(nodes)-len(set(nodes)&WAYPOINT),"duplicate event tile")
        base=choose_point(full,template_seed,occupied)
        clear=walk_component(m,pal,base,(),forbidden=occupied)
        for k,(x,y) in sorted(nodes.items()):
            if k in WAYPOINT:
                need((x,y) in clear,f"SR04 route waypoint cut by unrelated home event: {k}")
                continue
            approach=sorted(clear&{(x-1,y),(x+1,y),(x,y-1),(x,y+1)})
            need(approach,f"SR04 MapID {mid} {k} has no adjacent route when avoiding all event tiles")
            check["rows"][k]={"map":mid,"xy":[x,y],"approaches":approach}
        need(not clear&occupied and not clear&actors,"occupied event falsely counted as walkable")
        assets[mid]=(m,pal,full,occupied,clear)
        authored += mid!=3002
    start=check["rows"]["SN_BEDROOM_TO_1F"]
    m,pal,full,occupied,clear=assets[start["map"]]
    born=choose_point(full,tuple(start["xy"]),occupied)
    born_path=safe_path(clear,born,start["approaches"])
    need(born_path and born!=(0,0),
         f'SR04 Map3000 source spawn {born} cannot route to {start["xy"]} via {start["approaches"]}')
    check["bedroom_candidate"]=[3000,*born]
    check["bedroom_walk_to_stair"]=born_path
    for side in PAIRS:
        for key,peer in (side,side[::-1]):
            row=check["rows"][peer]
            mid=row["map"]
            m,pal,full,occupied,clear=assets[mid]
            arrival=choose_point(full,tuple(row["xy"]),occupied)
            route=safe_path(clear,arrival,row["approaches"])
            need(route and arrival not in occupied,
                 f'SR04 MapID {mid} source landing {arrival} cannot approach reciprocal {peer} {row["xy"]}: {row["approaches"]}')
            check["landings"][key]={"reciprocal":peer,"arrival":[mid,*arrival],
                                     "path_to_peer_approach":route,"touch_loop":False}
    landings=[tuple(v["arrival"]) for v in check["landings"].values()]
    need(len(set(landings))==len(landings),"reciprocal door arrival would collide with another door")
    need(set(check["landings"])=={k for pair in PAIRS for k in pair} and authored==3,
         "missing a reciprocal pair or imported a house")
    check["detached_overlay_digests"],overlay=bind_home(stage,report_dir,check,auth,stock_bytes=stock_bytes)
    check.update({"marker":PROOF,"scope":"real_exact_terrain_model_only","region":"SINNOH","source_anchors_unchanged":True,
                  "native_events_verified":0,"s13_pending_only":True,"approved_for_install":False})
    if not emit:
        return check,overlay
    with (report_dir.parent/"sinnoh-physical-home-only.json").open("x",encoding="utf8") as fp:
        json.dump(check,fp,indent=2,sort_keys=True);fp.write("\n")
    print(PROOF,"maps=4 proposed_pairs=3 actors=2 no_landing_loops=6 native=0 installed=0")
    print("PROPOSED ONLY BEDROOM",*check["bedroom_candidate"],"steps_to_stair=",len(born_path)-1)
    for k,v in sorted(check["landings"].items()):
        print("PROPOSED ONLY",k,*v["arrival"],"steps_to_peer=",len(v["path_to_peer_approach"])-1)


if __name__=="__main__":
    run(Path(sys.argv[1]),expected_ref=HEAD,after_audit=check_and_report)
