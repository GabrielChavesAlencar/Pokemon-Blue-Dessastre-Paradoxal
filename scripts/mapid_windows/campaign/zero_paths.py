"""Check actual event landings and all walkable approaches without launching the game."""
from collections import defaultdict
from scripts.mapid_windows.campaign.west import floors, occupied
from scripts.mapid_windows.campaign.legends import connected, neighbors
from scripts.mapid_windows.campaign.zero import ZERO
from scripts.mapid_windows.celadon_windows import check, loads


def audit_paths(root, descent):
    maps={mid:loads((root/f"Data/Map{mid}.rxdata").read_bytes()) for mid in [8002,*ZERO]}
    walk={mid:floors(obj)-occupied(obj) for mid,obj in maps.items()}
    maps[8051]=descent
    for eid in range(3,7):
        event=descent.attrs["@events"][eid].attrs
        page=event["@pages"][0].attrs
        check(page["@through"] and page["@trigger"]==0,"Expected action portal")
        pos=(event["@x"],event["@y"])
        check(pos in floors(descent),"No floor")
        walk[8051].add(pos)
    targets=defaultdict(set)
    links=[]
    for mid,obj in maps.items():
        for eid,event in obj.attrs["@events"].items():
            if mid==8002 and eid!=18:
                continue
            a=event.attrs
            targets[mid].add((a["@x"],a["@y"]))
            for page in a["@pages"]:
                for cmd in page.attrs["@list"]:
                    if cmd.attrs["@code"]!=201:
                        continue
                    mode,dest,x,y,*_=cmd.attrs["@parameters"]
                    check(mode==0 and (x,y) in walk[dest],f"Unsafe arrival from {mid}/{eid} at {dest}/{x}/{y}")
                    links.append((mid,eid,dest,(x,y)))
    reached=set()
    for src,eid,dest,start in links:
        zone=connected(walk[dest],start)
        for pos in targets[dest]:
            if pos in zone or zone.intersection(neighbors(pos)):
                reached.add((dest,pos))
    missing={(mid,p) for mid,points in targets.items() for p in points}-reached
    check(not missing,f"Unreachable from every landing {missing}")
    return len(links),len(reached)


def build(work):
    from scripts.mapid_windows.campaign.series import manifest
    from scripts.mapid_windows.celadon_windows import serialize,sha
    from scripts.mapid_windows.poco_kanto_west_stage import EVENT_CLASSES
    root=work/"dot-windows-campaign-witness-20261215/candidate"
    key="Data/Map8051.rxdata"
    before=manifest("zero")["files"][key]["after"]
    raw=(root/key).read_bytes()
    check(sha(raw)==before,"Wrong descent")
    descent=loads(raw)
    # Permit crossing earlier stations without automatically warping.
    for eid in range(3,7):
        page=descent.attrs["@events"][eid].attrs["@pages"][0].attrs
        check(page["@through"] and page["@trigger"]==1,"Unexpected station")
        page["@trigger"]=0
    data=serialize(descent,EVENT_CLASSES)
    paths=list(audit_paths(root,loads(data)))
    return {key:data},dict(files={key:dict(before=before,after=sha(data))},paths=paths,gameplay=False)
