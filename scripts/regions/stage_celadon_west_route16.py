"""Compose a read-only, preimage-gated Route 16 candidate. Never installs."""
from __future__ import annotations

import argparse, copy, json, re, struct
from collections import deque
from hashlib import sha256
from pathlib import Path

from audit import ROOT, inventory, load
from pilot import EVENT_CLASSES, command, if_scene, new_event, write_map
from server.ruby_marshal import text

HASHES = {
    114: "73f479f69016c0a017b9d70131540944b0cc9fcd52cf7a2ae3385f5c1ea95eff",
    136: "9f31405f15cf71f503d5607f3b8b530b232cdba7d987ffdef69f176aa8831ca3",
    137: "53533234e0a4fb66e6f9da3488d1858d8b372803726b8abef049879c73a9009d",
    138: "8dc356cd96f35eed3899a98c374de3e6abe88e7b2c39b451bdb78f66b761a423",
}
CITY=372
SOURCE_IDS=(136,137,138)
BASE_FILES=("Data/Map372.rxdata","Data/MapInfos.rxdata","Data/Tilesets.rxdata",
            "Data/map_connections.dat","Data/blue-kanto-install.json","Data/map_metadata.dat","Data/items.dat")
V6_OWNED_IDS={650,651,652}
# Exact original source transfer roles for the northern spur only.
WALKS={
    (136,7):((32,21),137,(11,3),0,1),
    (136,12):((27,21),137,(1,3),0,1),
    (136,13):((16,20),138,(4,7),8,1),
    (137,1):((0,3),136,(26,21),0,1),
    (137,2):((12,3),136,(33,21),0,1),
    (138,4):((4,8),136,(16,21),0,1),
}
SEALED={
    (136,6):((32,28),137,(11,12),0,1),
    (137,7):((12,12),136,(33,28),0,1),
    (137,8):((0,12),139,(26,8),0,1),
    (137,11):((10,16),137,(29,9),0,1),
    (137,12):((28,9),137,(9,16),0,1),
}
MOVE=((-1,0,4,6),(1,0,6,4),(0,-1,8,2),(0,1,2,8))
GFIELDS=("@passages","@priorities","@terrain_tags")
FLY_NAME="Kanto: Route 16 Fly gift [QA]"
FLY_AT=(4,2)
HOUSE_EXIT=(138,4,8)
HOUSE_THRESHOLD=(4,7)


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def demand(ok, description):
    if not ok:
        raise ValueError(description)


def file(root,rel):
    p=root/rel
    demand(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(root.resolve()),
           f"Missing/unsafe input: {rel}")
    return p


def pin(root,rel,pins):
    expected=pins.get(rel,"")
    p=file(root,rel)
    demand(re.fullmatch(r"[0-9a-f]{64}",expected) and digest(p)==expected,f"Unmatched preimage: {rel}")
    return p


def table(obj):
    raw=obj.data
    dims=struct.unpack("<5i",raw[:20])
    demand(len(raw)==20+2*dims[-1] and dims[-1]==dims[1]*dims[2]*dims[3],"Invalid Table extent")
    return dims,struct.unpack(f"<{dims[-1]}H",raw[20:])


def map_params(m,ts):
    a=m.attrs
    dims,layer=table(a["@data"])
    w,h=a["@width"],a["@height"]
    demand(dims[1:4]==(w,h,3),"Invalid RPG map layers")
    values=[table(ts.attrs[key])[1] for key in GFIELDS]
    return w,h,layer,*values


def passes(m,xy,code):
    w,h,layers,passages,priorities,terrain=m
    x,y=xy
    if not (0<=x<w and 0<=y<h):
        return False
    for z in (2,1,0):
        tid=layers[z*w*h+y*w+x]
        if not tid:
            continue
        tag=terrain[tid]
        if tag in (13,15):  # ordinary non-surf, non-bridge walking
            continue
        if tag in (1,5,6,7,8,9,11) or passages[tid]&0xf==0xf or passages[tid]&(1<<(code//2-1)):
            return False
        if priorities[tid]==0:
            return True
    return False  # empty outside art is not authenticated ground


def native_fully_blocked(m,xy):
    """Exact Essentials ordinary can-pass check for a ground-level indoor tile.

    A blank, solid event tile is not over_trigger?; Game_Player dispatches
    a Player Touch event when a step into it is blocked.
    """
    w,h,layers,passages,priorities,terrain=m
    x,y=xy
    demand(0<=x<w and 0<=y<h,"Indoor threshold outside source")
    for z in (2,1,0):
        tid=layers[z*w*h+y*w+x]
        if not tid or terrain[tid] in (13,15):
            continue
        if passages[tid]&0xf==0xf:
            return True
        if priorities[tid]==0:
            break
    return False


def traversal(source_maps,tiles,city_params=None):
    data={sid:map_params(m,tiles[m.attrs["@tileset_id"]]) for sid,m in source_maps.items()}
    c=city_params if city_params else data[114]
    route=data[136]
    # A north Cut route can adjoin the east border alongside the lower road.
    entries=[(136,route[0]-1,y) for y in range(min(c[1],route[1]))
             if passes(c,(0,y),4) and passes(route,(route[0]-1,y),6)]
    demand(entries,"No certified adjacent walking border cells")
    warp={(sid,*pos):(destination,*spawn) for ((sid,_),(pos,destination,spawn,_,_)) in WALKS.items()}
    demand(native_fully_blocked(data[138],HOUSE_EXIT[1:]),"Original exit is no longer a certified bump threshold")
    always_blocked={(136,37,28),(138,*FLY_AT)}|{(sid,*v[0]) for ((sid,_),v) in SEALED.items()}
    def reach(with_cut, starts=entries):
        blocked=always_blocked|({(136,47,26)} if not with_cut else set())
        seen=set(starts)-blocked
        todo=deque(seen)
        while todo:
            a=todo.popleft()
            sid,x,y=a
            for dx,dy,code,reverse in MOVE:
                raw=(sid,x+dx,y+dy)
                p=data[sid]
                door_bump=raw==HOUSE_EXIT and (x,y)==HOUSE_THRESHOLD and code==2
                if raw in blocked or not passes(p,(x,y),code) or not (door_bump or passes(p,raw[1:],reverse)):
                    continue
                b=warp.get(raw,raw)
                if b in seen or b in blocked:
                    continue
                # Never invent a landing tile with no certified floor.
                if not any(passes(data[b[0]],b[1:],direction) for direction in (2,4,6,8)):
                    continue
                todo.append(b)
                seen.add(b)
        return seen
    pre,post=reach(False),reach(True)
    demand(not any(mid==138 for mid,_,_ in pre),"Original Cut gate could be bypassed")
    stances=[p for p in ((4,3),(3,2),(5,2),(4,1)) if (138,*p) in post]
    demand(stances,"No certified route from city to original Fly NPC with Cut")
    back=reach(True,[(138,*stances[0])])
    return_rows=[p[2] for p in entries if p in back]
    if not return_rows:
        print("KANTO_ROUTE16_RETURN_DIAGNOSTIC", {sid:sum(1 for x in back if x[0]==sid) for sid in data})
        for mid, x, y in ((138,4,6),(138,4,7),(138,4,8),(136,16,21),(136,26,21),(136,33,21),(137,1,3),(137,11,3)):
            p=data[mid]
            print("RETURN_CELL",mid,x,y,"reachable",(mid,x,y) in back,"directions",[d for d in (2,4,6,8) if passes(p,(x,y),d)],"tiles",[p[2][z*p[0]*p[1]+y*p[0]+x] for z in (0,1,2)])
    demand(return_rows,"No signed path back from the Fly NPC to Celadon")
    return {"registered_border_rows":[x[2] for x in entries],"fly_stance":stances[0],
            "return_to_celadon_rows":return_rows,"house_exit":"native_touch_on_blocked_step","cut_blocks_fly":True,
            "walking_cells_before_cut":len(pre),"walking_cells_after_cut":len(post)}


def native_connection(before,dst):
    demand(isinstance(before,list) and before and all(isinstance(x,list) and len(x)==6 for x in before),
           "Unknown compiled connection format")
    demand(not any((r[0]==CITY and r[1]==b"W") or (r[3]==CITY and r[4]==b"W") or
                   dst in (r[0],r[3]) for r in before),"Conflicting existing Celadon west edge or occupied target")
    demand(any(r[0]==CITY and r[1]==b"E" or r[3]==CITY and r[4]==b"E" for r in before),
           "Existing Celadon east seam is absent; not the expected release")
    return before+[[CITY,b"W",0,dst,b"E",0]]


def source_values(source):
    infos, paths=inventory(source)
    for sid,h in HASHES.items():
        demand(sid in paths and digest(paths[sid])==h,f"Donor {sid} did not match exact witness")
    maps={sid:load(paths[sid]) for sid in HASHES}
    return infos,maps,load(file(source,"Data/Tilesets.rxdata"))


def match_tileset(src,before,source,base):
    demand(all(src.attrs[k]==before.attrs[k] for k in GFIELDS),"Tileset collision data differs")
    sa, ba=src.attrs,before.attrs
    provenance={}
    for family,snames,bnames in (
        ("Tilesets",[sa["@tileset_name"]],[ba["@tileset_name"]]),
        ("Autotiles",sa["@autotile_names"],ba["@autotile_names"])):
        demand(len(snames)==len(bnames),"Tileset graphic layout differs")
        for actual, present in zip(snames,bnames):
            a,b=text(actual),text(present)
            if not a and not b:
                continue
            demand(a and b and not any(c in a+b for c in "/\\:"),"Invalid graphic identity")
            expected=file(source,f"Graphics/{family}/{a}.png")
            t=f"Graphics/{family}/{b}.png"
            original=file(base,t)
            demand(digest(original)==digest(expected),f"Existing Kanto tileset graphic mismatch: {family}")
            provenance[t]=digest(original)
    return provenance


def exact_item_contract(path):
    """Audit compiled GameData rows, not an assumed HM numbering or PBS text."""
    return exact_item_rows(load(path))


def exact_item_rows(raw):
    demand(isinstance(raw,dict),"Unknown native item catalog")
    proof={}
    for sym,field,move in (("HM01",4,"CUT"),("HM02",4,"FLY"),("POKEFLUTE",1,None),("BICYCLE",2,None)):
        record=raw.get(sym)
        demand(record is not None and record.name=="GameData::Item",f"Missing native item {sym}")
        row=record.attrs
        actual_move=text(row.get("@move")) or None
        demand(text(row.get("@id"))==sym and row.get("@field_use")==field and actual_move==move and
               row.get("@consumable") is False,f"Wrong compiled move or item type for {sym}")
        if move is None:
            demand("KeyItem" in {text(x) for x in row.get("@flags",[])},f"Missing key-item flag for {sym}")
        proof[sym]={"move":move,"field_use":field,"consumable":False,"pocket_preserved":row.get("@pocket")}
    return proof


def prep(base, source, plan, output):
    base,source=base.resolve(),source.resolve()
    output=output.resolve()
    demand(not output.exists() and not output.is_relative_to(base) and not output.is_relative_to(source),
           "Choose an isolated, nonexistent output outside input copies")
    locked=plan.get("pinned",{})
    p={key:pin(base,key,locked) for key in BASE_FILES}
    tools=exact_item_contract(p["Data/items.dat"])
    archived=json.loads((ROOT/"android/poco-20261214/manifest.json").read_text(encoding="utf-8-sig"))
    known=archived["protected_game_file_sha256"]
    demand(all(locked[key]==known[key] for key in BASE_FILES if key in known),"Not the archived POCO shared base")
    registry=json.loads(p["Data/blue-kanto-install.json"].read_text(encoding="utf8"))["maps"]
    demand(registry["114"]==CITY and all(str(s) not in registry for s in SOURCE_IDS),"Unexpected native map registry")
    ids={int(k):v for k,v in plan.get("targets",{}).items()}
    demand(set(ids)==set(SOURCE_IDS) and len(set(ids.values()))==3 and
           all(type(i) is int and 200<=i<=999 and i not in registry.values() for i in ids.values()),
           "Three explicit unused Kanto IDs are required")
    map_infos, on_disk=inventory(base)
    demand(not set(ids.values())&(map_infos.keys()|on_disk.keys()|V6_OWNED_IDS),"Native MapID already occupied")
    src_infos, maps, src_tiles=source_values(source)
    city=load(p["Data/Map372.rxdata"])
    before=city.attrs
    proven=maps[114].attrs
    demand(all(before[k]==proven[k] for k in ("@width","@height","@data")),
           "Celadon donor geometry differs from the actual city map")
    native=load(p["Data/Tilesets.rxdata"])
    pinned_art=match_tileset(src_tiles[proven["@tileset_id"]],native[before["@tileset_id"]],source,base)
    for sid in SOURCE_IDS:
        k=plan.get("tilesets",{}).get(str(sid))
        demand(type(k) is int and 0<k<len(native) and native[k] is not None,"Verified existing tileset slot is mandatory")
        pinned_art.update(match_tileset(src_tiles[maps[sid].attrs["@tileset_id"]],native[k],source,base))
    geo=traversal(maps,src_tiles,map_params(city,native[before["@tileset_id"]]))
    conns=load(p["Data/map_connections.dat"])
    joined=native_connection(conns,ids[136])
    for (sid,eid),(xy,dest,landing,direction,fade) in (WALKS|SEALED).items():
        e=maps[sid].attrs["@events"][eid].attrs
        source_warps=[c.attrs["@parameters"] for page in e["@pages"] for c in page.attrs["@list"] if c.attrs["@code"]==201]
        demand((e["@x"],e["@y"])==xy and [0,dest,*landing,direction,fade] in source_warps,"Signed original door changed")
    assets={}
    def actor(e,sid,eid):
        raw=text(e.attrs["@pages"][0].attrs["@graphic"].attrs["@character_name"])
        demand(raw and not any(c in raw for c in "/\\:"),"Invalid original actor graphic")
        character=f"BlueKantoR16_{sid}_{eid}"
        assets[f"Graphics/Characters/{character}.png"]=file(source,f"Graphics/Characters/{raw}.png").read_bytes()
        return character.encode()
    for sid in SOURCE_IDS:
        m=maps[sid].attrs
        keep={}
        for (i,eid),(at,dst,xy,d,fade) in WALKS.items():
            if i==sid:
                ops=[command(201,0,ids[dst],*xy,d,fade)]
                keep[eid]=new_event(m["@events"][eid],ops,1,b"")
        for i,eid in SEALED:
            if i==sid:
                keep[eid]=new_event(m["@events"][eid],[command(355,b'pbMessage("A passagem da Ciclovia ainda esta fechada.")')],0,b"")
        for eid,xy in ({1:(37,28),3:(47,26)} if sid==136 else ({1:FLY_AT} if sid==138 else {})).items():
            e=m["@events"][eid]
            demand((e.attrs["@x"],e.attrs["@y"])==xy,"Signed event moved")
            graphic=actor(e,sid,eid)
            if sid==138:
                owner=json.dumps([ids[138],eid,FLY_NAME,list(FLY_AT),list(geo["fly_stance"])])
                ops=[command(355,f"BlueKantoRoute16Fly.on_interact(@event_id, get_character(0), {owner})".encode())]
            elif eid==3:
                owner=json.dumps([ids[136],eid,text(e.attrs["@name"]),list(xy),None]).replace(", null]",", nil]")
                condition=f"BlueKantoRoute16Fly.cut_allowed?(@event_id, get_character(0), {owner}) && pbCut"
                ops=if_scene(condition.encode("ascii"),[command(355,b"pbSmashThisEvent",indent=1)])
            else:
                ops=[command(355,b'pbMessage("Um Snorlax esta dormindo e bloqueia a Ciclovia.")')]
            keep[eid]=new_event(e,ops,0,graphic)
            if sid==138:
                keep[eid].attrs["@name"]=FLY_NAME.encode()
            elif eid==3:
                page=keep[eid].attrs["@pages"][0].attrs
                page.update({"@direction_fix":True,"@walk_anime":False,"@step_anime":False})
        m["@events"]=keep
        m["@tileset_id"]=plan["tilesets"][str(sid)]
        info=copy.deepcopy(src_infos[sid])
        info.attrs.update({"@parent_id":CITY if sid==136 else ids[136],
                           "@order":max(v.attrs["@order"] for v in map_infos.values())+1})
        map_infos[ids[sid]]=info
    out_data=output/"Data"
    out_data.mkdir(parents=True)
    for sid in SOURCE_IDS:
        out=out_data/f"Map{ids[sid]:03}.rxdata"
        write_map(out,maps[sid],EVENT_CLASSES)
        demand(load(out)==maps[sid],"Failed native map round-trip")
    write_map(out_data/"MapInfos.rxdata",map_infos)
    write_map(out_data/"map_connections.dat",joined)
    demand(load(out_data/"MapInfos.rxdata")==map_infos and load(out_data/"map_connections.dat")==joined,
           "Native index or connections failed round-trip")
    for rel,raw in assets.items():
        target=output/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(raw)
    (output/"SOURCE_ONLY_NOT_INSTALLABLE.json").write_text(json.dumps({
        "new_mapids":ids,"source_preimages":HASHES,"protected_preimages":locked,"graphics_preimages":pinned_art,
        "new_west_connection":[CITY,"W",0,ids[136],"E",0],"graph":geo,"pending_runtime_bundle":True,
        "compiled_tool_witness":tools,"route16_cut_badge":"KANTO:CASCADE","fly_field_badge":"KANTO:THUNDER",
        "snorlax_disabled_separate_from_fly_gift":True,
        "new_events":[list(k) for k in WALKS],"existing_region_maps_written":False,
        "original_city_unchanged":True,"shared_tilesets_unchanged":True,"retail_cycling_road_still_sealed":True,
        "native_gameplay_validated":False,"installed":False,
        "candidate_sha256":{x.relative_to(output).as_posix():digest(x) for x in output.rglob("*") if x.is_file()}
    },indent=2)+"\n",encoding="utf8")


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--source",type=Path,required=True)
    a.add_argument("--base",type=Path)
    a.add_argument("--plan",type=Path)
    a.add_argument("--out",type=Path)
    q=a.parse_args()
    if q.base is None and q.plan is None and q.out is None:
        _,m,t=source_values(q.source)
        print("KANTO_ROUTE16_DONOR_PATH_OK",json.dumps(traversal(m,t)))
    elif q.base and q.plan and q.out:
        prep(q.base,q.source,json.loads(q.plan.read_text(encoding="utf8")),q.out)
    else:
        raise SystemExit("Supply all of --base, --plan and --out, or use donor-only proof")


if __name__=="__main__":
    main()
