"""A04aa · Derive a static academy walk witness on the two authenticated palettes."""
from hashlib import sha256

import paldea_academy_foyer as foyer
import paldea_cabo_poco as cabo
import paldea_mesagoza as city

MARKER="MAPID_PALDEA_A04AA_ACADEMY_WALK_EXPECTATION_OK"
INDEX="Data/MapInfos.rxdata"
CITY_MAP="Data/Map8002.rxdata"
PINS={8002:"b2c7b134a8134ddbd0f5ab7bc25982633b4e76c1571b573e0256d4b864ad7c34",
      8031:"ad20833f580400b63377c7aa035ddc3b60b9e4749e68d707ffdecff96a7a5b4b"}
PREDECESSOR={"run":47487691178,"job":145573034734,
             "head":"db1fa42cb78a103f6fc2e20bcf577e5a8da2d2e8",
             "marker":"MAPID_PALDEA_A04Z_MESAGOZA_SOUTH_NATIVE_WIN_LOSS_ROUNDTRIP_OK",
             "decisions":[1,2],"physical_touches":4,"closed_cap_refusals":6,"save_writes":0,
             "landing":[8002,26,42,8]}
DIRECTIONS={(0,1):(2,1,8),(-1,0):(4,2,4),(1,0):(6,4,2),(0,-1):(8,8,1)}


def mask(planes,w,h,passages,pos,bits):
    x,y=pos
    return (0<=x<w and 0<=y<h and
            all(not row[x+y*w] or not passages[row[x+y*w]]&bits for row in planes))


def leg(planes,w,h,passages,points):
    cabo.need(len(planes)==3 and all(len(p)==w*h for p in planes) and len(points)>=2,
              "unexpected walk witness shape")
    directions=[]
    for a,b in zip(points,points[1:]):
        direction=DIRECTIONS.get((b[0]-a[0],b[1]-a[1]))
        cabo.need(direction is not None, f"not one physical step: {a} to {b}")
        key,out,incoming=direction
        cabo.need(mask(planes,w,h,passages,a,out) and mask(planes,w,h,passages,b,incoming),
                  f"step blocked: {a} to {b}")
        directions.append(key)
    return directions


def closed(planes,w,h,passages,cap):
    return all(not mask(planes,w,h,passages,cap,b) for b in (1,2,4,8))


def audit(layout,city_tiles,city_pass,foyer_tiles,foyer_pass,foyer_priority):
    city.audit(layout,city_tiles,city_pass)
    foyer.verify(foyer_tiles,foyer_pass,foyer_priority)
    w,h=layout["width"],layout["height"]
    front=city.BOUNDARIES[-1]
    cabo.need(front==("academy_front",(26,9),(26,8),foyer.KEY,foyer.ID)
              and foyer.DOOR==(15,23) and foyer.LANDMARKS["entrance_approach"]==(15,22)
              and city.MARKS["south_gate"]==tuple(PREDECESSOR["landing"][1:3]),
              "approved approach is no longer exact")
    plaza=tuple((26,y) for y in range(42,8,-1))
    hall=tuple((15,y) for y in range(22,8,-1))
    cabo.need(hall[-1]==foyer.LANDMARKS["reception_front"],"foyer now needs an unreviewed route")
    stair=[(x,y) for x,y in plaza if 12<=y<=17]
    cabo.need(len(stair)==6 and all(city_tiles[0][x+y*w] in city.STAIR_TOP+city.STAIR_BOTTOM
                                  for x,y in stair),"misses the six authentic stair tiles")
    cabo.need(all(closed(city_tiles,w,h,city_pass,row[2]) for row in city.BOUNDARIES)
              and closed(foyer_tiles,foyer.W,foyer.H,foyer_pass,foyer.DOOR)
              and all(closed(foyer_tiles,foyer.W,foyer.H,foyer_pass,x) for x in foyer.STAIRS),
              "a boundary or foyer stair became passable")
    ascent=leg(city_tiles,w,h,city_pass,plaza)
    descent=leg(city_tiles,w,h,city_pass,plaza[::-1])
    enter=leg(foyer_tiles,foyer.W,foyer.H,foyer_pass,hall)
    leave=leg(foyer_tiles,foyer.W,foyer.H,foyer_pass,hall[::-1])
    return {"marker":MARKER,"predecessor_a04z":PREDECESSOR,"candidate_tiles":
            {"city":8002,"separate_foyer":8031},"city":{"start":list(plaza[0]),"approach":list(plaza[-1]),
            "stair_tiles":[list(pt) for pt in stair],"ascent":ascent,"descent":descent,"closed_caps":4},
            "foyer":{"start":list(hall[0]),"reception":list(hall[-1]),
            "inward":enter,"return":leave,"closed_door":list(foyer.DOOR),"closed_stairs":6},
            "steps_static":len(ascent)+len(descent)+len(enter)+len(leave),
            "maps_generated":0,"native_academy_traversal":False,"active_transfers":0,"installed":False,
            "save_writes":0,"a04_accepted":False,"a05_enabled":False}


def verify_source(read_file,layout,registry,catalog):
    city_files,_city=city.prepare(read_file,"source",layout,registry,catalog)
    foyer_files,_foyer=foyer.prepare(read_file,registry,catalog)
    for mid,raw in [(8002,city_files[CITY_MAP]),(8031,foyer_files[foyer.MAP])]:
        cabo.need(sha256(raw).hexdigest()==PINS[mid],"unreviewed source terrain bytes")
        a=cabo.loads(raw).attrs
        cabo.need(not a["@events"] and not a["@encounter_list"],"scratch map acquired actors")
    old,_,cp,art=cabo.anchor_pallet(read_file,"source",expected_open_id=city.ID)
    old2,fp,prio=foyer.anchor(read_file)
    cabo.need(old==old2 and art=="Outside" and len(old)==221,
              "two palettes no longer anchored to the same authenticated read-only index")
    return audit(layout,city.terrain(layout),cp,foyer.geometry(),fp,prio)
