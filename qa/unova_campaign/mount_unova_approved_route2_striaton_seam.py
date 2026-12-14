"""Bind the approved Route 2 V2 and Striaton south entrance only in disposable QA."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct

from audit_unova_route2_next_batch import audit
from build_johto_events import command, event_page
from mount_unova_r01_v5 import GAME_CLASSES, ROOT, need, transfers
from mount_unova_route2_approved_static import apply_event, NORTH_EDGE, NORTH_STOP, BLOCK_TILE, FLAG_TILE
from mount_unova_striaton_approved_pair import compose, mask, CITY, GYM, CITY_LAND
from mount_unova_independent_geometry import route
from server.ruby_marshal import loads
from stage import serialize

ROAD=4047


def bind(stock, work, archive):
    road=work/"route"
    plaza=work/"striaton"
    work.mkdir()
    audit(stock,road,archive)
    compose(stock,plaza,archive)
    a=road/"road/opening-overlay"
    b=plaza/"overlay"
    stock_data=stock/"Data"
    at,bt,orig=(loads((d/"Tilesets.rxdata").read_bytes()) for d in (a/"Data",b/"Data",stock_data))
    ai,bi,oi=(loads((d/"MapInfos.rxdata").read_bytes()) for d in (a/"Data",b/"Data",stock_data))
    need(at[:len(orig)]==bt[:len(orig)]==orig and len(bt)==len(orig)+2,
         "An existing tileset changed or the Striaton palette count drifted")
    need(all(ai.get(k)==v==bi.get(k) for k,v in oi.items()) and
         set(bi)-set(oi)=={CITY,GYM} and not ({CITY,GYM,4040,4048,4018}&set(ai)),
         "Map ownership, reserved access or existing IDs changed")
    need(len({p.attrs["@tileset_name"] for p in at[len(orig):]+bt[len(orig):]})==
         len(at)+len(bt)-2*len(orig),"QA tileset names collide")
    maps={i:loads((src/"Data"/f"Map{i}.rxdata").read_bytes()) for i,src in ((ROAD,a),(CITY,b),(GYM,b))}
    r,c,g=(maps[i] for i in (ROAD,CITY,GYM))
    for i,m in ((CITY,c),(GYM,g)):
        need(m.attrs["@tileset_id"]==len(orig)+(i==GYM),"Striaton tilesets are not in QA slots")
        entry=deepcopy(bt[m.attrs["@tileset_id"]])
        entry.attrs["@id"]=len(at)
        m.attrs["@tileset_id"]=len(at)
        at.append(entry)
        index=deepcopy(bi[i])
        index.attrs["@order"]=max(p.attrs["@order"] for p in ai.values())+1
        ai[i]=index
    spec=json.loads((ROOT/"qa/mapid_lab/unova-striaton-v1-geometry.json").read_bytes())
    sx,sy=spec["geometry"]["route2_reference_port"]
    scale=spec["geometry"]["uniform_transform"]
    south=(int(sx*scale//32),int(sy*scale//32))
    land=(south[0], south[1]-1)
    need(south==(53,26) and land==(53,25),"New reference port needs review")
    cm=mask(c,at)
    need({south,land,CITY_LAND}<=route(cm,(47,12)) and
         not any(x in (0,76) or y in (0,27) for x,y in cm),
         "Authored south ingress is not part of the plaza; do not open a corridor")
    rm=mask(r,at)
    need(NORTH_STOP in rm and NORTH_EDGE not in rm and (15,42) not in rm,
         "Closed Route 2 or Strength baseline changed")
    width=r.attrs["@width"]
    table=r.attrs["@data"]
    cell=20+2*(NORTH_EDGE[1]*width+NORTH_EDGE[0])
    data=bytearray(table.data)
    need(struct.unpack_from("<H",data,cell)==(BLOCK_TILE,),"North edge is not sealed in the input")
    struct.pack_into("<H",data,cell,FLAG_TILE)
    table.data=bytes(data)
    need(mask(r,at)==rm|{NORTH_EDGE} and mask(c,at)==cm,"Unexpected change to walkable cells")
    prior={i:deepcopy(m.attrs["@events"]) for i,m in maps.items()}
    contract=((r,4,NORTH_EDGE,CITY,land,8,"BlueUnovaStriatonAccess.can_enter?"),
              (c,2,south,ROAD,NORTH_STOP,2,"BlueUnovaStriatonAccess.can_return?"))
    for m,eid,threshold,dst,arrival,face,guard in contract:
        need(eid not in m.attrs["@events"],"New gate would replace an event")
        page=event_page(warp=(dst,*arrival),touch=True)
        transfer,terminator=page.attrs["@list"]
        transfer.attrs["@indent"]=1
        transfer.attrs["@parameters"][4]=face
        page.attrs["@list"]=[command(111,12,guard.encode("utf-8")),transfer,command(412),terminator]
        apply_event(m,eid,threshold,page,"Unova QA gated Route 2 Striaton seam")
    for i,m in maps.items():
        entries=m.attrs["@events"]
        need(all(entries[k]==v for k,v in prior[i].items()),"Existing event changed")
    need(sorted(t[1][1] for t in transfers(r))==[4005,CITY] and
         sorted(t[1][1] for t in transfers(c))==[ROAD,GYM] and
         [t[1][1] for t in transfers(g)]==[CITY],"A forbidden destination was added")
    script=(Path(__file__).parent/"un03_striaton_access_gate.rb").read_text("utf-8")
    for k,v in (("[12,0]",NORTH_EDGE),("[12,27]",south)):
        need(script.count(k)==1,"Historical guard drifted")
        script=script.replace(k,f"[{v[0]},{v[1]}]")
    (work/"gate.rb").write_bytes(script.encode("utf-8"))
    out=work/"seam-data"
    out.mkdir()
    for i,m in maps.items():
        raw=serialize(m,GAME_CLASSES)
        need(loads(raw)==m,"Map changed on serialize")
        (out/f"Map{i}.rxdata").write_bytes(raw)
    for n,value in (("MapInfos.rxdata",ai),("Tilesets.rxdata",at)):
        raw=serialize(value)
        need(loads(raw)==value,"Shared registry changed on serialize")
        (out/n).write_bytes(raw)
    evidence={"route_edge":NORTH_EDGE,"city_arrival":land,"city_return_trigger":south,
              "route_return_arrival":NORTH_STOP,"existing_opening_and_striaton_events_preserved":True,
              "release":False,"tested_in_engine":False,"new_ids_reserved":False,
              "sha256":{f.name:sha256(f.read_bytes()).hexdigest() for f in sorted(out.iterdir())}}
    (work/"receipt.json").write_text(json.dumps(evidence,indent=2)+"\n",encoding="utf-8")
    print("UNOVA_APPROVED_ROUTE2_STRIATON_SEAM_STATIC_OK")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for opt in ("stock","work","archive"): p.add_argument("--"+opt,type=Path,required=True)
    v=p.parse_args()
    bind(v.stock,v.work,v.archive)
