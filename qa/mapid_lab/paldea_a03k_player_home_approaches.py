"""Derive kinematic 8027/8000 walkthroughs without opening a grid tile or placing an event."""
from hashlib import sha256
import paldea_a03j_player_home as home
import paldea_a04aa_academy_approach as walk

cabo = home.cabo
MARKER = "MAPID_PALDEA_A03K_8027_8000_RECIPROCAL_APPROACHES_SEALED_OK"
PINS = {8000:"8c8f81cda80ab6dd6745c2317bc314873ecc0cacbf7725da2c7926f58a6f79ed",
        8027:"f5fbd78a6de51e05b8986e3541c373ccf4a39f6f909a844539811fb761a9d56d"}
# These are proposed QA placements for the already-drawn 2D terrain, not
# native or official coordinates. Return poses are adjacent dry cells, not caps.
PORTS = {
    "upstairs_stair": (8027,(16,19),6,(17,19),(8027,26,4,2)),
    "downstairs_stair": (8027,(26,4),8,(26,3),(8027,16,19,4)),
    "front_exit": (8027,(26,24),2,(26,25),(8000,10,12,2)),
    "front_entry": (8000,(10,12),8,(10,11),(8027,26,24,8)),
}
PAIR = {"upstairs_stair":"downstairs_stair","downstairs_stair":"upstairs_stair",
        "front_exit":"front_entry","front_entry":"front_exit"}
DIR_BY_KEY = {v[0]:k for k,v in walk.DIRECTIONS.items()}


def path(*corners):
    cells=[corners[0]]
    for end in corners[1:]:
        current=cells[-1]
        dx,dy=end[0]-current[0],end[1]-current[1]
        cabo.need(bool(dx)!=bool(dy),"waypoint must be one straight segment")
        sx,sy=(dx>0)-(dx<0),(dy>0)-(dy<0)
        for _ in range(abs(dx)+abs(dy)):
            current=(current[0]+sx,current[1]+sy)
            cells.append(current)
    return tuple(cells)


def plans():
    return {"up":(8027,path(home.UP["desk_front"],(9,19),home.UP["stair_approach"])),
            "down":(8027,path(home.DOWN["stairs_approach"],(26,9),home.DOWN["kitchen_approach"],
                              home.DOWN["living_approach"],(26,17),home.DOWN["entryway"])),
            "porch":(8000,path(home.EXTERIOR_LANDMARK,(10,13),(13,13),(13,12)))}


def exact_pass(inside,outside):
    # A03f includes the precise facade tile + route floor bits; A04x supplies
    # the indoor value subset. Unknown cells must never silently appear dry.
    cabo.need(outside["passage_table_sha256"]==cabo.TABLE_HASHES["@passages"]
              and outside["palette"]=="Outside" and inside["table_sha256"]==home.foyer.TABLES
              and inside["proof"]["palette_art_sha256"]==home.foyer.ART_SHA,
              "detached Paldea route palette receipt no longer matches")
    ip=[15]*568
    i_priority=[0]*568
    for k,v in inside["passage"].items():
        ip[int(k)]=v
    for k,v in inside["priority"].items():
        i_priority[int(k)]=v
    op={int(k):v for k,v in outside["used_passage_nibbles"].items()}
    return ip,i_priority,op


def audit(exterior,indoor_planes,i_pass,prio,outdoor_planes,o_pass,ports=None):
    home.verify(indoor_planes,i_pass,prio)
    cabo.need(sha256(cabo.pack(exterior,1,outdoor_planes)).hexdigest()==PINS[8000]
              and sha256(cabo.pack({"width":home.W,"height":home.H},home.foyer.SLOT,indoor_planes)).hexdigest()==PINS[8027],
              "original terrain bytes no longer match A01/A03j")
    data={8027:(indoor_planes,home.W,home.H,i_pass),8000:(outdoor_planes,exterior["width"],exterior["height"],o_pass)}
    edges=ports if ports is not None else PORTS
    cabo.need(edges==PORTS and len(set((v[0],v[3]) for v in edges.values()))==4,
              "home route needs exactly the four audited reciprocal caps")
    anchors={"upstairs_stair":home.CAPS["upstairs_stair"],"downstairs_stair":home.CAPS["downstairs_stair"],
             "front_exit":home.CAPS["front_door"],"front_entry":(10,11)}
    closures={}
    for key,(mid,at,d,cap,target) in edges.items():
        planes,w,h,ps=data[mid]
        tx,ty=DIR_BY_KEY[d]
        back=edges[PAIR[key]]
        cabo.need(cap==anchors[key]==(at[0]+tx,at[1]+ty) and target==(
                  back[0],*back[1],10-back[2]) and target[1:3]!=back[3],
                  "not a reciprocal, retrigger-free arrival")
        i=cap[0]+cap[1]*w
        expected=((home.WALL,home.STAIR) if key.endswith("_stair") else
                  (home.WALL,0) if key=="front_exit" else (1994,0))
        cabo.need((planes[1][i],planes[2][i])==expected and
                  walk.closed(planes,w,h,ps,cap) and walk.mask(planes,w,h,ps,at,15),
                  f"missing sealed aperture or dry approach for {key}")
        closures[key]=True
    nx,ny=exterior["landmarks"]["nemona_home_front"]
    cabo.need((nx,ny)!=(10,12) and all(not (mid==8000 and at==(nx,ny)) for mid,at,*_ in edges.values()),
              "Nemona's front may not substitute as a port")
    lengths={}
    for name,(mid,cells) in plans().items():
        p,w,h,bits=data[mid]
        witness=walk.leg(p,w,h,bits,cells)
        reverse=walk.leg(p,w,h,bits,cells[::-1])
        cabo.need(witness==[10-k for k in reversed(reverse)],f"non-reciprocal walk: {name}")
        cabo.need(not any((mid,xy) in {(v[0],v[3]) for v in edges.values()} for xy in cells),
                  "sealed baseline route attempts to step on an aperture")
        lengths[name]=(len(witness),len(reverse))
    return {"marker":MARKER,"lengths":lengths,"steps":sum(sum(v) for v in lengths.values()),
            "closed_caps":list(closures),"expected_future_touch_pairs":2,
            "live_transfers":0,"mapinfos_written":False,"region_owner_created":False,
            "fallback_or_spawn_certified":False,"installed":False}
