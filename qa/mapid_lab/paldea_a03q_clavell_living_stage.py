"""A03q · Add only the first Clavell Action to an in-memory A03p home fixture."""
from hashlib import sha256

import paldea_a03p_first_mom_native_stage as predecessor
import paldea_a03n_physical_prologue as intro
import paldea_a05d_actor_placeholders as placeholder
from build_johto_events import EVENT_CLASSES

house,cabo,path=predecessor.house,intro.cabo,intro.path
MARKER="MAPID_PALDEA_A03Q_CLAVELL_FIRST_LIVING_ROOM_COLD_SOURCE_OK"
PREVIOUS=(47520641877,145676009621,"b2c7b81f2bc53b8e30cb6aafc9e5f6c61929b958")
CLAVELL=452
CLAVELL_PNG="Graphics/Characters/NPC_FRLG_Gentleman.png"
ROOM="Data/Map8027.rxdata"
ROUTE_CORNERS=((22,9),(25,9),(25,17),(22,17))


def route_proof(inside_receipt,outside_receipt,exterior,points=None):
    ip,prio,op=path.exact_pass(inside_receipt,outside_receipt)
    inner=house.home.geometry()
    prior=intro.topology(exterior,inner,cabo.layout(exterior),ip,prio,op)
    cells=path.path(*ROUTE_CORNERS) if points is None else tuple(points)
    wanted=path.path(*ROUTE_CORNERS)
    blockers={(22,8),(22,16),*(cap for mid,at,d,cap,target in path.PORTS.values() if mid==8027)}
    cabo.need(prior["steps"]==106 and cells==wanted and len(set(cells))==len(cells) and
              not (set(cells)&blockers) and cells[-1]==intro.ROLES[1][3][:2],
              "not the exact dry detour between physical actors")
    dirs=path.walk.leg(inner,house.home.W,house.home.H,ip,cells)
    back=path.walk.leg(inner,house.home.W,house.home.H,ip,cells[::-1])
    cabo.need(len(dirs)==14 and dirs==[10-x for x in reversed(back)],"nonreciprocal Clavell approach")
    return [[d,*xy,True] for d,xy in zip(dirs,cells[1:])]


def prepare(read,files,inside_receipt,outside_receipt,exterior,points=None):
    """No runtime, persisted story state, writes, or active page is created."""
    steps=route_proof(inside_receipt,outside_receipt,exterior,points)
    _,png,blob,size=placeholder.CANDIDATES["clavell"]
    cabo.need(png=="NPC_FRLG_Gentleman.png" and blob==intro.CLAVELL_ART_BLOB,
              "Clavell's provisional Kanto source changed")
    boxes=placeholder.prepare_rgba(read(CLAVELL_PNG),blob,size)
    if len(boxes)!=16:
        raise ValueError("provisional Kanto field grid requires 16 exact frames")
    prior=predecessor.with_mom(read,files)
    r=cabo.loads(prior[ROOM])
    before=dict(r.attrs)
    row=intro.ROLES[1]
    cabo.need(before["@events"].keys()=={401,402,403,451} and
              row==(452,8027,(22,16),(22,17,8),intro.CLAVELL,0,"clavell_living"),
              "Clavell conflicts with house event ownership or facing")
    r.attrs["@events"]={**before["@events"],CLAVELL:intro.make_event(row)}
    rendered=cabo.serialize(r,EVENT_CLASSES)
    after=cabo.loads(rendered).attrs
    cabo.need(after["@events"]==r.attrs["@events"] and
              all(after[k]==v for k,v in before.items() if k!="@events"),
              "Clavell changed sealed geometry or the existing Mom/door pages")
    return {**prior,ROOM:rendered},{
        "marker":MARKER,"predecessor_windows":list(PREVIOUS),"actors":[451,452],
        "ordinary_steps_from_mom":len(steps),"steps":steps,"new_pages_live_at_rest":0,
        "source_effect":"one dialogue only","provisional_kanto_blob":blob,"frames":len(boxes),
        "map_sha256":sha256(rendered).hexdigest(),"new_ids":0,"save_writes":0,"native_verified":False,
        "starter_granted":False,"owner_or_checkpoint_changed":False,"installed":False}
