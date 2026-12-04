"""Hoenn physical Birch opening: narrow, in-memory candidate on authenticated donor tiles.
No profile/installer/save change. Existing BoM runtime must independently prove its ownership.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import struct
from urllib.request import urlopen

from hoenn_lab_inventory import QA, ROOT, REV, read_entries, fetch
from hoenn_lab_package import supplementary
from pilot_hoenn import (BORDERS, HOME_EXIT_X, HOME_EXIT_Y, HOME_INSIDE, HOME_OUTSIDE, PEOPLE, START,
                         WARP_PAIRS, append_event, event_page, open_tile, reachable,
                         starter_ball_positions, serialize, EVENT_CLASSES)
from server.ruby_marshal import loads,text

MAPS={7:2000,8:2004,12:2006,101:2001}
ALLOWED={7,8,101}
STOCK="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
BALL="a1b61e465160523f3bf050c64095c3417d3237a0"
BALL_SIZE=8737
ROUTE="BlueMapIDHoennBirchPhysical.rescue"
SELECT="BlueMapIDHoennBirchPhysical.choose"
STARTERS=("TREECKO","TORCHIC","MUDKIP")
MARKER="MAPID_HOENN_PHYSICAL_BIRCH_DONOR_APPROACH_AND_EVENT_CANDIDATE_ONLY"

def need(ok,message):
    if not ok:
        raise ValueError(message)

def sha(raw): return hashlib.sha256(raw).hexdigest()

def read_ball():
    url=f"https://raw.githubusercontent.com/HazyCrazy/Pokemon-Decades/{STOCK}/Graphics/Characters/Object_Ball.png"
    with urlopen(url,timeout=20) as f:
        need(f.geturl()==url,"unexpected stock art redirect")
        return f.read(BALL_SIZE+1)

def verify_ball(raw):
    need(len(raw)==BALL_SIZE and hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==BALL and
         raw[:8]==b"\x89PNG\r\n\x1a\n" and raw[12:16]==b"IHDR","wrong existing ball sprite")
    w,h,depth,mode=struct.unpack(">IIBB",raw[16:26])
    need(w>0 and h>0 and w%4==h%4==0 and depth==8 and mode in (3,6),"wrong authored map sheet geometry")
    return dict(path="Graphics/Characters/Object_Ball.png",git_blob=BALL,sha256=sha(raw),shape=[w,h])

def authored_scope():
    ledger,allowed=read_entries()
    context=json.loads((QA/"hoenn_lab_candidate.json").read_text(encoding="utf-8"))
    need(context["author_revision"]==REV and set(MAPS)<=allowed,"wrong protected region registry")
    model={r["source_id"]:r for r in context["maps"] if r["origin"]=="author"}
    raw={}
    for src,dst in MAPS.items():
        key=f"Data/Map{src:03d}.rxdata"
        need(model[src]["id"]==dst and model[src]["blob"]==ledger[key]["sha"],
             "old Hoenn map or current projected MapID mismatch")
        raw[src]=fetch(key,ledger)
    infos=loads(fetch("Data/MapInfos.rxdata",ledger))
    palettes=loads(supplementary("Data/Tilesets.rxdata",ledger))
    maps={src:loads(value) for src,value in raw.items()}
    need(all(m.name=="RPG::Map" for m in maps.values()),"bad source world")
    need([text(infos[i].attrs["@name"]) for i in (7,101)]==["Littleroot Town","Route 101"],
         "wrong named donor routes")
    tiles={src:palettes[m.attrs["@tileset_id"]] for src,m in maps.items()}
    return maps,tiles,ledger

def scope_edges(maps,tiles):
    edges={}
    def opened(p):
        mid,x,y=p
        return open_tile(maps[mid],tiles[mid],x,y)
    def mutual(a,b):
        need(opened(a) and opened(b),"closed launch/door standing coordinate")
        edges.setdefault(a,[]).append(b)
        edges.setdefault(b,[]).append(a)
    pairs=[(a,ar,b,br) for a,ar,b,br in WARP_PAIRS if (a[0],b[0]) in ((7,8),(8,8))]
    need(pairs==[
      ((7,5,8),HOME_OUTSIDE,(8,HOME_EXIT_X[0],HOME_EXIT_Y),HOME_INSIDE),
      ((8,10,4),(8,10,5),(8,28,3),(8,28,4))] and START==(8,25,6),"old home or stair geometry changed")
    ports=[]
    for a,pa,b,pb in pairs:
        mutual(pa,pb)
        ports.append([[MAPS[a[0]],*a[1:]], [MAPS[b[0]],*pb[1:]],
                      [MAPS[b[0]],*b[1:]], [MAPS[a[0]],*pa[1:]]])
    need(BORDERS[:2]==((7,"North",101,"South"),(12,"South",101,"North")),"old Littleroot or Oldale border changed")
    def border(mid,north):
        m=maps[mid].attrs
        return [(mid,x,0 if north else m["@height"]-1) for x in range(m["@width"])]
    bridges={}
    for label,first,north,second,north2 in (("south",7,True,101,False),("north",12,False,101,True)):
        pairs=[(a,b) for a,b in zip(border(first,north),border(second,north2)) if opened(a) and opened(b)]
        need(pairs,"empty exact donor border")
        bridges[label]=pairs
        # Oldale is only measured, never used as an alternative starting path.
        if label=="south":
            for a,b in pairs:
                mutual(a,b)
    return edges,ports,bridges

def physical_layout(maps,tiles):
    edges,home,bridges=scope_edges(maps,tiles)
    story_cells={(8,26,4),(8,4,9),HOME_INSIDE,HOME_OUTSIDE}
    trigger={(101,10,18),(101,11,18)}
    stand={(8,26,3),(8,4,8)}
    for _,b in bridges["south"]:
        need((b[0],b[1],b[2]-1) in trigger,"entering from Littleroot could miss the existing rescue trigger")
    reachable(START,story_cells|trigger,tiles,maps,edges,stand)
    balls=starter_ball_positions(maps,tiles,edges,story_cells|trigger)
    approaches={(mid,x,y+1) for (mid,x,y) in balls}
    need(len(approaches)==3,"the starter actions overlap")
    reachable(START,story_cells|trigger|approaches,tiles,maps,edges,stand|set(balls))
    visited_without_notice=reachable(START,set(),tiles,maps,edges,stand|set(balls)|trigger,exhaust=True)
    need(visited_without_notice.isdisjoint(approaches),
         "ground reach bypasses the two source-rescue trigger tiles")
    return dict(start=[MAPS[START[0]],*START[1:]], home_port_anchors=home,
        home_door_exists_on_projected_map=False,source_border_cells={
           k:[[[MAPS[a[0]],*a[1:]],[MAPS[b[0]],*b[1:]]] for a,b in v] for k,v in bridges.items()},
        rescue_points=sorted((x,y) for _,x,y in trigger),
        ball_scope=[dict(species=sp,at=[x,y],stand=[x,y+1,8]) for (_,x,y),sp in zip(balls,STARTERS)],
        return_to_littleroot_possible_on_donor=True,north_gate_not_installed=True,
        actual_mapid_birch_runtime_receipt=False)

def create_route(authentic,read_projected,layout):
    src=authentic[101]
    raw=read_projected("Data/Map2001.rxdata")
    staged=loads(raw)
    a=staged.attrs
    need(staged.name==src.name=="RPG::Map" and all(a[k]==src.attrs[k] for k in ("@width","@height","@data")) and
        not a["@events"] and not a["@encounter_list"],"Map2001 is not the owned empty HR06 terrain")
    before=deepcopy(a)
    for x,y in layout["rescue_points"]:
        append_event(staged,f"HN_BirchRescue_{x}",x,y,event_page(script=ROUTE,touch=True))
    for e in layout["ball_scope"]:
        x,y=e["at"]
        append_event(staged,f"HN_BirchBag_{e['species']}",x,y,
                     event_page(script=f"{SELECT}(:{e['species']})",sprite="Object_Ball"))
    merged=serialize(staged,EVENT_CLASSES)
    out=loads(merged).attrs
    need({k:v for k,v in out.items() if k!="@events"}=={k:v for k,v in before.items() if k!="@events"} and
         set(out["@events"])=={1,2,3,4,5},"terrain or another map changed")
    for i,event in out["@events"].items():
        p=event.attrs["@pages"][0].attrs
        g=p["@graphic"].attrs
        t=[(l.attrs["@code"],l.attrs["@parameters"]) for l in p["@list"]]
        need(p["@trigger"]==(1 if i<=2 else 0) and bool(p["@through"])==(i<=2) and
             text(g["@character_name"])==("" if i<=2 else "Object_Ball") and
             t==[(355,[(ROUTE if i<=2 else f"{SELECT}(:{STARTERS[i-3]})").encode("ascii")]),(0,[])],
             "unconfirmed callbacks or unowned command codes")
    return merged

def main():
    maps,tiles,_=authored_scope()
    art=verify_ball(read_ball())
    layout=physical_layout(maps,tiles)
    # Reproduce the inherited projection's clearing of executable donor events, not a game install.
    clean=deepcopy(maps[101])
    removed=len(clean.attrs["@events"])
    clean.attrs["@events"]={}
    clean.attrs["@encounter_list"]=[]
    test=serialize(clean,EVENT_CLASSES)
    projected={"Data/Map2001.rxdata":test}
    after=create_route(maps,projected.__getitem__,layout)
    events=loads(after).attrs["@events"]
    print(json.dumps(dict(marker=MARKER,layout=layout,ball=art,
           event_ids={text(ev.attrs["@name"]):i for i,ev in events.items()},
           unrelated_donor_events_not_imported=removed,route_bytes_sha256=sha(after),files_written=0,
           active_game_events=False,starter_grants=0,home_gates_or_title_modified=False),ensure_ascii=False))

if __name__=="__main__":
    main()
