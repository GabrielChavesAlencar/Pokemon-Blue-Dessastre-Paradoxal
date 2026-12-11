"""Map the approved next R07 seams without opening the west branch or the next campaigns."""
from pathlib import Path
from collections import deque
import json
import sys

import kalos_windows_r06_cross_approval as src

E, W = 5112, 5113
EPORT = ((0,20),(1,20))
WPORT = ((110,20),(109,20))
PRESERVE = {(14,0),(14,1),(36,20),(35,20)}
SEALED = {E:{(16,29)},W:{(19,20),(2,34),(49,16),(99,15)}}
ACTORS = {E:{401:(2,19),501:(2,21)},W:{501:(25,22)}}
WALK = {"grass","sand","paving","bridge"}

def check(tiles, start, end):
    src.require(start in tiles and end in tiles, "approved starting point inaccessible")
    d={start:0}; q=deque([start])
    while q:
        here=q.popleft()
        if here==end: return d[here]
        for p in src.neighbors(*here):
            if p not in tiles or p in d: continue
            d[p]=d[here]+1
            q.append(p)
    raise ValueError("approved R07 approach disconnected")

def main():
    root=Path.cwd(); pin=root/"kalos-provenance"; src.pin(pin,src.PIN)
    floors={}
    authored=src.read_json(root)[E]
    for mid,shape in [(E,[37,36]),(W,[111,52])]:
        row=authored[str(mid)]
        w,h=shape
        src.require(row["size"]==shape and len(row["roles"])==h and all(len(r)==w for r in row["roles"]),
                    "R07 approved grid size changed")
        floor=src.dry_rows(row["roles"],WALK)
        src.require(not (floor&SEALED[mid]) and len(set(ACTORS[mid].values()))==len(ACTORS[mid]),
                    "later sealed approach or actor became ambiguous")
        floors[mid]=floor
    src.require(PRESERVE<=floors[E] and set(EPORT)<=floors[E] and set(WPORT)<=floors[W],
                "R06, Camphrier, or bridge landing obstructed")
    for mid,portal,landing in [(E,EPORT[0],EPORT[1]),(W,WPORT[0],WPORT[1])]:
        src.require(sum(abs(a-b) for a,b in zip(portal,landing))==1 and
                    not {portal,landing}&set(ACTORS[mid].values()), "bridge/actor collision")
    paths=[]
    for mid,start in [(E,EPORT[1]),(W,WPORT[1])]:
        floor=floors[mid]-set(ACTORS[mid].values())-{EPORT[0] if mid==E else WPORT[0]}
        for ev,p in ACTORS[mid].items():
            options=[q for q in src.neighbors(*p) if q in floor]
            ok=[]
            for q in options:
                try: ok.append(check(floor,start,q))
                except ValueError: continue
            src.require(ok,"R07 actor approach unreachable")
            paths.append([mid,ev,min(ok)])
    sys.path[:0]=[str(pin/"qa/kalos_fossil_windows"),str(pin/"scripts/regions"),str(pin)]
    import kalos_opening_bundle as bundle
    import kalos_route_seven as seven
    src.require(Path(seven.__file__).resolve().is_relative_to(pin) and seven.BRIDGE==("R07_LESTE","R07_OESTE"),
                "wrong existing bridge guard owner")
    page=bundle.event_page(warp=(W,*WPORT[1]),touch=True)
    seven.apply_gate(page)
    ops=page.attrs["@list"]
    src.require([o.attrs["@code"] for o in ops]==[111,201,0,411,355,0,412,0] and
                ops[0].attrs["@parameters"]==[12,b"BlueKalosRouteSeven.bridge_open?"] and
                ops[4].attrs["@parameters"]==[b"BlueKalosRouteSeven.bridge_blocked"],
                "west bridge must not be opened by the earlier R06 dialogue")
    print("MAPID_KALOS_R07_APPROVED_NEXT_SEAMS_OK "+json.dumps({
        "east_west":[EPORT,WPORT],"actor_approaches":paths,
        "guard":"BlueKalosRouteSeven.bridge_open?","mounted":False,"native":False,
        "later_ports_opened":0,"requires":["Parfum Flute loan", "native Snorlax defeat or capture"],
    },sort_keys=True))

if __name__=="__main__":
    main()
