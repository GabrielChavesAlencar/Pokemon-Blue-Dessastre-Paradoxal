"""Read-only topology check of the entire Teal Mask finale itinerary.

A mounted guard is a possible edge only; its live story predicates are separate.
No native gameplay, collision data, actors, mounts or portals are modified here.
"""
from collections import deque
import argparse
from hashlib import sha256
import json
from pathlib import Path

from compose_approved_opening_transfers import read_cells
from mount_approved_mossui_center import FRONT,OUTSIDE_CAP,ARRIVAL,INSIDE_CAP,COUNTER
from mount_approved_player_home import connected
from stage_approved_kitakami_den import ACTORS as DEN_EDGES
from stage_approved_kitakami_signs import EVENTS as SIGN_EDGES
from stage_approved_kitakami_masks import ACTORS as MASK_ACTORS
from stage_approved_opening_art import child,require

TOWN=8063
MAPS=(8063,8065,8073,8074,8075,8076,8078)


def check(base):
    base=base.resolve(strict=True)
    receipt=json.loads(child(base,"kitakami-main-ending-source.json").read_bytes())
    maps={}
    for mid in MAPS:
        raw=child(base,f"Data/Map{mid}.rxdata").read_bytes()
        obj,(w,h),tile=read_cells(raw)
        events=obj.attrs["@events"]
        taken={(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
        dry={(i%w,i//w) for i,t in enumerate(tile[:w*h]) if t==385}-taken
        groups={}
        for here in sorted(dry):
            if here not in groups:
                part=connected(dry,here)
                root=min(part)
                for point in part:groups[point]=(mid,root)
        maps[mid]={"groups":groups,"events":events,"sha256":sha256(raw).hexdigest()}

    def anchor(mid,xy):
        key=maps[mid]["groups"].get(tuple(xy))
        require(key is not None,f"Unsigned previous approach on Map{mid}: {xy}")
        return key

    edges={}
    def bind(name,mid,event_pos,stance,dest):
        to,x,y,_=dest
        event,=(e for e in maps[mid]["events"].values() if
                (e.attrs["@x"],e.attrs["@y"])==event_pos)
        page,=event.attrs["@pages"]
        commands=page.attrs["@list"]
        warp,=(line.attrs["@parameters"] for line in commands if line.attrs["@code"]==201)
        guard,=(line for line in commands if line.attrs["@code"]==111)
        require(page.attrs["@trigger"]==0 and not page.attrs["@through"] and
                warp[:4]==[0,to,x,y] and guard.attrs["@parameters"][0]==12,
                f"Changed conditional edge {name}")
        require(abs(event_pos[0]-stance[0])+abs(event_pos[1]-stance[1])==1,"Unreachable transfer trigger")
        edges.setdefault(anchor(mid,stance),[]).append((anchor(to,(x,y)),name))

    for name,(mid,at,xy,_,dest) in SIGN_EDGES.items():
        if dest and mid in maps and dest[0] in maps:
            bind(name,mid,at,xy,dest)
    for name,(mid,at,xy,_,dest) in DEN_EDGES.items():
        if dest and mid in maps and dest[0] in maps:
            bind(name,mid,at,xy,dest)
    bind("mossui_center_enter",TOWN,OUTSIDE_CAP,FRONT,(TOWN,*ARRIVAL,8))
    bind("mossui_center_leave",TOWN,INSIDE_CAP,ARRIVAL,(TOWN,*FRONT,2))

    def link(start,goal):
        queue=deque([start])
        prev={start:None}
        while queue:
            here=queue.popleft()
            if here==goal:
                path=[]
                while prev[here] is not None:
                    here,name=prev[here]
                    path.append(name)
                return path[::-1]
            for stop,name in edges.get(here,()):
                if stop not in prev:
                    prev[stop]=(here,name)
                    queue.append(stop)
        return None

    scenes={name:anchor(row["mapid"],row["stance"]) for name,row in receipt["new_bindings"].items()}
    den,_,ogerpon_stance,*_=MASK_ACTORS["ogerpon"]
    scenes["ogerpon"]=anchor(den,ogerpon_stance)
    scenes["farewell"]=anchor(TOWN,COUNTER)
    legs={}
    for first,last in zip(("ogerpon","apology","kieran","ogerpon","carmine"),
                          ("apology","kieran","ogerpon","carmine","farewell")):
        legs[f"{first}_to_{last}"]=link(scenes[first],scenes[last])
    bad=[name for name,links in legs.items() if links is None]
    return {"geographic_legs":legs,"unconnected_itinerary":bad,"guard_state_simulated":False,
            "campaign_installed":False,"engine_tested":False,"scene_components":scenes,
            "input_map_sha256":{mid:r["sha256"] for mid,r in maps.items()}}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--base",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    require(not a.out.exists(),"Use fresh itinerary receipt")
    result=check(a.base)
    a.out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print("PALDEA_TEAL_FINALE_TOPOLOGY",result["geographic_legs"])
