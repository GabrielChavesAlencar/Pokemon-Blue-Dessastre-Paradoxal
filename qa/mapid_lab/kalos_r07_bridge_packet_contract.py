"""Read-back proof for a future R07 overlay, without enabling it in R06 or the installer."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

import kalos_windows_r06_cross_approval as prior
from kalos_r07_bridge_next_inputs import E, W, EPORT, WPORT, SEALED, WALK, ACTORS, check

def native_event(b, eid, position, label, page):
    return b.ruby("RPG::Event", id=eid, x=position[0], y=position[1],
                  name=label.encode("ascii"), pages=[page])

def actor(b, eid, position, name, method):
    # A verified QA witness marker, not a shipping character asset.
    return native_event(b,eid,position,name,b.event_page(script=method,sprite="Object ball"))

def transfer(b, seven, here, there, eid, dst, gated):
    goal=there[1]
    step=tuple(a-b for a,b in zip(goal,there[0]))
    page=b.event_page(warp=(dst,*goal),touch=True)
    page.attrs["@list"][0].attrs["@parameters"][4]=prior.FACING[step]
    if gated:
        seven.apply_gate(page)
    return native_event(b,eid,here[0],"QA_R07_BRIDGE",page)

def build(b, cam, seven, authored):
    pre_dry=prior.floors(authored)
    earlier, _=prior.project(prior.PAIRS,pre_dry,b,cam)
    east_exact=earlier[E]
    prior.require(set(east_exact)=={1,2},"must start with exact R06-era east events")
    next_east=deepcopy(east_exact)
    next_west={}
    original=b.opening_layouts(route_seven=True)
    def source_event(area, neighbor):
        links=original[area]["links"]
        return next(port.get("event",idx) for idx,(target,port) in
                    enumerate(sorted(links.items()),1) if target==neighbor)
    es=source_event("R07_LESTE","R07_OESTE")
    ws=source_event("R07_OESTE","R07_LESTE")
    prior.require(es==3 and ws==1,"R07 bridge source event ownership changed")
    next_east[es]=transfer(b,seven,EPORT,WPORT,es,W,True)
    next_west[ws]=transfer(b,seven,WPORT,EPORT,ws,E,False)
    e_name=cam.NPCS["R07_LESTE"][0][2]
    prior.require(e_name=="KALOS_CLOSED_BRIDGE_SIGN","east sign owner changed")
    next_east[401]=actor(b,401,ACTORS[E][401],e_name,"BlueKalosRouteSeven.bridge_sign")
    for area,mid,events in [("R07_LESTE",E,next_east),("R07_OESTE",W,next_west)]:
        eid,_,name,method=seven.NPCS[area][0]
        prior.require(eid==501,"bridge service owner changed")
        events[eid]=actor(b,eid,ACTORS[mid][eid],name,"BlueKalosRouteSeven."+method)
    result={E:next_east,W:next_west}
    prior.require(set(next_east)=={1,2,3,401,501} and set(next_west)=={1,501}
                  and {i:next_east[i] for i in (1,2)}==east_exact,"old or later gate did not stay exact")
    geom=authored[E]
    for mid in (E,W):
        row=geom[str(mid)]
        tiles=prior.dry_rows(row["roles"],WALK)
        prior.require(not tiles&SEALED[mid],"later bridge/castle/cave port unsealed")
        spots={(e.attrs["@x"],e.attrs["@y"]) for e in result[mid].values()}
        prior.require(len(spots)==len(result[mid]) and spots<=tiles,
                      "future bridge actor/portal collides or not dry")
        start=EPORT[1] if mid==E else WPORT[1]
        reachable=tiles-spots
        for event in result[mid].values():
            p=(event.attrs["@x"],event.attrs["@y"])
            prior.require(any(_reachable(reachable,start,q) for q in prior.neighbors(*p)),
                          "future actor or gate inaccessible")
    ops=next_east[es].attrs["@pages"][0].attrs["@list"]
    prior.require([x.attrs["@code"] for x in ops]==[111,201,0,411,355,0,412,0] and
                  ops[0].attrs["@parameters"]==[12,b"BlueKalosRouteSeven.bridge_open?"] and
                  ops[1].attrs["@parameters"]==[0,W,109,20,4,0],
                  "new gate cannot be unconditional or depend on the R06 keeper")
    back=next_west[ws].attrs["@pages"][0].attrs["@list"]
    prior.require([x.attrs["@code"] for x in back]==[201,0] and
                  back[0].attrs["@parameters"]==[0,E,1,20,6,0],
                  "one-way strand on R07 west must not be introduced")
    return result

def _reachable(floor, start, p):
    try:
        check(floor,start,p)
        return True
    except ValueError:
        return False

def main():
    root=Path.cwd();p=root/"kalos-provenance";prior.pin(p,prior.PIN)
    sys.path[:0]=[str(p/"qa/kalos_fossil_windows"),str(p/"scripts/regions"),str(p)]
    import kalos_opening_bundle as b
    import kalos_camphrier as cam
    import kalos_route_seven as seven
    prior.require(all(Path(x.__file__).resolve().is_relative_to(p) for x in (b,cam,seven)),
                  "event tools from unpinned source")
    records=build(b,cam,seven,prior.read_json(root))
    blob=b.serialize(records,b.EVENT_CLASSES)
    prior.require(b.loads(blob)==records,"RGSS event packet readback mismatch")
    print("MAPID_KALOS_R07_BRIDGE_PACKET_CONTRACT_OK "+json.dumps({
        "preserved_r06_east_events":[1,2],"candidate_east_events":sorted(records[E]),
        "candidate_west_events":sorted(records[W]),"event_sha256":sha256(blob).hexdigest(),
        "native":False,"maps_written":0,"opened_later_ports":0,"installer":False},sort_keys=True))
if __name__=="__main__":
    main()
