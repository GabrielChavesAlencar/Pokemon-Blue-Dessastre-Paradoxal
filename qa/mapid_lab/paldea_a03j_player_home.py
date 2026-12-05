"""Source-only 8027 terrain; both house floors and all doorways stay sealed."""
from collections import deque
from hashlib import sha256

import paldea_academy_foyer as foyer

cabo = foyer.cabo
MAP_ID, KEY = 8027, "paldea:sv:player_home"
OUTSIDE_ID, OUTSIDE_KEY = 8000, "paldea:sv:cabo_poco"
W, H = 36, 26
MARKER = "MAPID_PALDEA_A03J_HOME_TWO_FLOORS_SEALED_OK"
WALL, FLOOR, STAIR = foyer.WALL, (387,395,396,397,398), 391
DIVIDERS = {0,17,18,35}
EXTERIOR_LANDMARK = (10,12)  # readonly existing A01 aesthetic approach, not a transfer
CAPS = {"upstairs_stair": (17,19), "downstairs_stair": (26,3), "front_door": (26,25)}
UP = {"desk_front": (9,6), "bedside": (6,13), "room_circulation": (11,13), "stair_approach": (16,19)}
DOWN = {"stairs_approach": (26,4), "kitchen_approach": (22,9), "living_approach": (22,17),
        "entryway": (26,24)}
BORDER = {(x,y) for x in range(W) for y in range(H)
          if x in DIVIDERS or y <= 2 or y == H-1} | set(CAPS.values())
FURNITURE_4X2 = ((451,452,453,454),(459,460,461,462))
SHELF_2 = ((525,526),)
FURNITURE = (((8,5), SHELF_2), ((3,11), FURNITURE_4X2),
             ((2,4), SHELF_2), ((12,16), SHELF_2),
             ((20,6), FURNITURE_4X2), ((20,15), SHELF_2), ((23,16), SHELF_2))


def ownership(registry,catalog,exterior):
    ids = cabo.validate(registry)
    for key,id_ in ((KEY,MAP_ID),(OUTSIDE_KEY,OUTSIDE_ID)):
        reserved = registry["maps"].get(key,{})
        matches = [m for m in catalog["maps"] if m["id"]==id_ or m["key"]==key]
        cabo.need(catalog["owner"]=="paldea" and ids.get(id_)==key and reserved.get("owner")=="paldea"
                  and reserved.get("state")=="reserved" and reserved.get("evidence")==cabo.PLAN
                  and len(matches)==1 and (matches[0]["key"],matches[0]["id"],matches[0]["state"])
                  ==(key,id_,"reference_only"),f"unreviewed player-home reservation: {key}")
    stamps = [v for v in exterior["stamps"] if v["pattern"] in ("player_home","nemona_home")]
    cabo.need(exterior["map_id"]==OUTSIDE_ID and exterior["key"]==OUTSIDE_KEY
              and exterior["landmarks"]["player_home_front"]==list(EXTERIOR_LANDMARK)
              and stamps==[{"at":[8,7],"pattern":"player_home"},{"at":[23,13],"pattern":"nemona_home"}],
              "existing Cabo Poco house landmarks differ; do not link the wrong facade")


def geometry():
    p = [[0]*(W*H) for _ in range(3)]
    for y in range(H):
        for x in range(W):
            i=x+y*W
            p[0][i]=FLOOR[(x+y+2*(x>=19))%len(FLOOR)]
            if (x,y) in BORDER:
                p[1][i]=WALL
    for (x0,y0),art in FURNITURE:
        for dy,row in enumerate(art):
            for dx,tile in enumerate(row):
                i=x0+dx+(y0+dy)*W
                cabo.need(not p[1][i],"home furniture overlaps wall")
                p[1][i]=tile
    for which in ("upstairs_stair","downstairs_stair"):
        x,y=CAPS[which]
        p[2][x+y*W]=STAIR
    return p


def verify(p,passage,priority):
    cabo.need(len(p)==3 and all(len(layer)==W*H for layer in p),"wrong house dimensions")
    cabo.need(all(tile in FLOOR and passage[tile]&15==0 and priority[tile]==0 for tile in p[0]),
              "house base floor differs from audited palette")
    stairs={CAPS["upstairs_stair"],CAPS["downstairs_stair"]}
    cabo.need({(i%W,i//W) for i,v in enumerate(p[2]) if v}==stairs and
              all(p[2][x+y*W]==STAIR and priority[STAIR]>0 for x,y in stairs),
              "decorative stairs changed or could be rendered as free floor")

    def clear(pos,bit):
        x,y=pos
        return 0<=x<W and 0<=y<H and all(
            not layer[x+y*W] or not passage[layer[x+y*W]]&bit for layer in p)

    def visit(seed):
        found,queue={seed},deque([seed])
        while queue:
            x,y=here=queue.popleft()
            for dx,dy,out,into in cabo.DIR:
                there=x+dx,y+dy
                if there not in found and clear(here,out) and clear(there,into):
                    found.add(there)
                    queue.append(there)
        return found

    solid=set(BORDER)
    for x,y in BORDER:
        cabo.need(p[1][x+y*W]==WALL and all(not clear((x,y),b) for b in (1,2,4,8)),
                  "house perimeter, stair or front door must remain sealed")
    for (x0,y0),art in FURNITURE:
        for dy,row in enumerate(art):
            for dx,tile in enumerate(row):
                x,y=x0+dx,y0+dy
                solid.add((x,y))
                cabo.need(p[1][x+y*W]==tile and all(not clear((x,y),b) for b in (1,2,4,8)),
                          "home furniture must remain solid")
    up,down=visit(UP["desk_front"]),visit(DOWN["entryway"])
    walkable={(x,y) for x in range(W) for y in range(H)} - solid
    cabo.need(up|down==walkable and not up&down and all(x<17 for x,y in up) and all(x>18 for x,y in down),
              "house floors cannot cross or lose required walkable terrain")
    for points,component in ((UP,up),(DOWN,down)):
        cabo.need(all(pt in component and visit(pt)==component for pt in points.values()),
                  "house is missing a two-way approach")
    return len(up),len(down)


def compose(registry,catalog,exterior,passage,priority):
    ownership(registry,catalog,exterior)
    p=geometry()
    up,down=verify(p,passage,priority)
    raw=cabo.pack({"width":W,"height":H},foyer.SLOT,p)
    attrs=cabo.loads(raw).attrs
    cabo.need(attrs["@width"]==W and attrs["@height"]==H and attrs["@tileset_id"]==foyer.SLOT
              and not attrs["@events"] and not attrs["@encounter_list"]
              and not attrs["@autoplay_bgm"] and not attrs["@autoplay_bgs"],
              "occupied house logic is not authorized by this terrain proof")
    return raw, {"marker":MARKER, "map_id":MAP_ID, "map_sha256":sha256(raw).hexdigest(),
                 "width":W, "height":H, "upstairs_cells":up, "downstairs_cells":down,
                 "floor_components":2, "sealed_caps":len(CAPS), "landmarks":len(UP)+len(DOWN),
                 "live_events":0, "transfers":0, "mapinfos_written":False,
                 "owner_activated":False, "safe_fallback_certified":False, "installed":False}
