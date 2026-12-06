"""Read-only admission for the three-map Route 3 native control."""
import re
from collections import deque
import json
import alola_melemele_meadow as meadow

from alola_route03_meadow import ROUTE,MEADOW,CAVE,compose,seed
from alola_seaward_native_admission import admit as admit_pair
import alola_route03_north as north
from build_johto_events import EVENT_CLASSES
from galar_postwick_pilot import safe_file
from server.ruby_marshal import loads
from stage import serialize


def admit(game):
    game=game.resolve(strict=True)
    index=loads(safe_file(game,"Data/MapInfos.rxdata",4_000_000))
    north.need(ROUTE not in index and
        not any(re.fullmatch(r"map0*6012\.rxdata",p.name,re.I) for p in (game/"Data").iterdir()),
        "Route 3 is already owned by this game")
    pair, receipt=admit_pair(game)
    tiles=loads(safe_file(game,"Data/Tilesets.rxdata",8_000_000))
    slot=receipt["native_slots"][MEADOW]
    plan=north.load_plan()
    layers, walls, _=north.geometry(plan)
    north.audit_palette(game,tiles,slot,plan,layers,walls)
    source=compose(seed())
    result={}
    for mid,blob in source.items():
        record=loads(blob)
        record.attrs["@tileset_id"]=receipt["native_slots"].get(mid,slot)
        result[mid]=serialize(record,EVENT_CLASSES)
    north.need(result[CAVE]==pair[CAVE] and
        {k:v for k,v in loads(result[MEADOW]).attrs["@events"].items() if k!=902}
        ==loads(pair[MEADOW]).attrs["@events"],"existing Seaward branch changed")
    receipt.update(source_maps=[ROUTE,MEADOW,CAVE],native_slots={**receipt["native_slots"],ROUTE:slot},
                   checked_actions=4, installed=False)
    return result,receipt


def itinerary():
    """Deterministic tile-by-tile path in both directions on the reviewed meadow floor."""
    plan=meadow.load_plan()
    _, walls, _=meadow.geometry(plan)
    w,h=plan["size"]
    floor={(x,y) for y in range(h) for x in range(w)}-walls
    directions=((4,-1,0),(6,1,0),(2,0,1),(8,0,-1))
    out={}
    start=tuple(plan["anchors"]["route3_approach"])
    stop=tuple(plan["anchors"]["seaward_approach"])
    for origin,goal in ((start,stop),(stop,start)):
        q=deque([origin])
        previous={origin:None}
        while q and goal not in previous:
            old=q.popleft()
            for d,dx,dy in directions:
                nxt=(old[0]+dx,old[1]+dy)
                if nxt in floor and nxt not in previous:
                    previous[nxt]=(old,d)
                    q.append(nxt)
        north.need(goal in previous,"the pinned meadow path has no dry witness")
        cur=goal
        count=0
        while cur!=origin:
            last,step=previous[cur]
            out[",".join(map(str,(*last,*goal)))]=step
            cur=last
            count+=1
        north.need(39<=count<90,"unreasonable meadow control length")
    return (json.dumps(out,sort_keys=True)+"\n").encode("ascii")
