"""Source-only prologue crosswalk. No game directories, writes, story flags or approvals."""
import ast
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/"scripts/regions")]
from server.ruby_marshal import loads

QA = "qa/mapid_lab/"
DATA = "data/regions/"
CANDIDATE = QA+"sinnoh_lab_candidate.json"
PLAN = QA+"sinnoh_physical_prologue_crosswalk.json"
LEDGER = QA+"extended_registry.json"
MAIN_SOURCE = "scripts/regions/sinnoh_private_visual.py"
MARKER = "MAPID_SINNOH_PHYSICAL_PROLOGUE_OWNER_CROSSWALK_OK"
MAPS = {"SINNOH_PLAYER_BEDROOM":3000,"SINNOH_PLAYER_HOUSE_1F":3001,"SINNOH_TWINLEAF_TOWN":3002,
        "SINNOH_BARRY_HOUSE":3003,"SINNOH_ROUTE_201":3004,"SINNOH_LAKE_VERITY":3005,
        "SINNOH_VERITY_LAKEFRONT":3009}
MAP_SYMBOL = {mid:k for k,mid in MAPS.items()}
STARTERS = {"TURTWIG":"SN_BALL_TURTWIG","CHIMCHAR":"SN_BALL_CHIMCHAR","PIPLUP":"SN_BALL_PIPLUP"}
ANCHOR_KEYS = {
    3000:{"SN_BEDROOM_TO_1F"},3001:{"SN_1F_TO_BEDROOM","SN_1F_TO_TWINLEAF","SN_NPC_MOTHER"},
    3002:{"SN_TOWN_TO_HOME","SN_TOWN_TO_BARRY_HOME","SN_TOWN_TO_ROUTE201"},
    3003:{"SN_BARRY_HOME_TO_TOWN","SN_NPC_BARRY_INTRO"},3004:{"SN_ROUTE201_TO_TOWN"},
    3005:{"SN_NPC_ROWAN_BRIEFCASE",*STARTERS.values()},
}
ROUTE = [3002,"N",2,3004,"S",0]
LAKEFRONT = [3009,"E",0,3004,"W",4]


def need(value, reason):
    if not value:
        raise ValueError(reason)


def read(p):
    return json.loads((ROOT/p).read_bytes())


def constants(script):
    return {st.targets[0].id:ast.literal_eval(st.value) for st in ast.parse(script).body
            if isinstance(st,ast.Assign) and isinstance(st.targets[0],ast.Name) and
            st.targets[0].id in ("DONOR","LAKEFRONT_SOURCE","ANCHORS","INTERIOR_ANCHORS","INTERIOR_SIZES","CONTINUOUS")}


def audit_sources(plan=None, registry=None, candidate=None):
    p = read(PLAN) if plan is None else plan
    registry = read(LEDGER) if registry is None else registry
    candidate = read(CANDIDATE) if candidate is None else candidate
    aud = constants((ROOT/MAIN_SOURCE).read_bytes())
    need(p["schema"] == "blue-mapid-sinnoh-prologue-terrain-crosswalk-v1" and
         p["approved_for_install"] is False and p["can_publish"] is False and
         type(p["native_events"]) is int and p["native_events"] == 0 and
         p["lineage"] == "SR03_SR04_144_TERRAIN" and p["reference_not_live"] == "J11C_author_only" and
         p["event_approval"] == {"candidate_map_ids_only":True,"no_direct_route201_to_lake":True,
                                 "requires_signed_native_event_receipt":True} and
         p["pending_new_only"] == {"adapter":"BlueMapIDLabRegionalStart","predicate":"prologue_pending?",
                                   "register":"record_prologue_starter!","region":"SINNOH","legacy_static_only":True},
         "an unproved Sinnoh event or the legacy profile policy was changed")
    ids = p["map_crosswalk"]
    need(ids.keys() == MAPS.keys(),"unexpected prologue island")
    for sym,mid in MAPS.items():
        row = ids[sym]
        key = "sinnoh:shared:"+sym.removeprefix("SINNOH_").lower()
        c = [r for r in candidate["maps"] if r["symbol"] == sym or r["mapid"] == mid or r["key"] == key]
        reg = registry["maps"].get(key,{})
        need(row["id"] == mid and row["key"] == key and len(c) == 1 and
             c[0] == {"symbol":sym,"reference_index":row["symbol_reference_only"],"mapid":mid,"key":key} and
             [k for k,r in registry["maps"].items() if r["id"] == mid] == [key] and
             (reg.get("id"),reg.get("state"),reg.get("owner")) == (mid,"reserved","sinnoh"),
             f"role {sym} is not exclusively reserved")
        if sym in aud["INTERIOR_SIZES"]:
            need(row["source"] == "project_authored" and row["donor"] is None and
                 row["size"] == list(aud["INTERIOR_SIZES"][sym]) and
                 row["tileset"] == "BlueLab_sinnoh_authored_homes" and
                 row["title"] == sym.removeprefix("SINNOH_").replace("_"," ").title(),
                 f"wrong SR04 authored interior {sym}")
        else:
            source,title,dim = (aud["LAKEFRONT_SOURCE"] if mid == 3009 else aud["DONOR"][sym])
            need((row["source"],row["donor"],row["title"],row["size"],row["tileset"]) ==
                 ("donor_terrain",source,title.decode("ascii"),list(dim),f"BlueLab_sinnoh_{mid}"),
                 f"wrong SR03 exterior source {sym}")
    want = {}
    for mid,keys in ANCHOR_KEYS.items():
        for key in keys:
            x,y = (aud["INTERIOR_ANCHORS"]|aud["ANCHORS"])[key]
            want[key] = [mid,x,y]
    need(p["candidate_only_anchors"] == want, "source anchor changed or native coordinate fabricated")
    peer = p["terrain_frontiers"]
    actual = aud["CONTINUOUS"][0]
    need([MAPS[actual[0]],*actual[1:3],MAPS[actual[3]],*actual[4:6]] ==
         ROUTE == peer["south_twinleaf_to_route201"] and peer["lakefront_to_route201"] == LAKEFRONT,
         "unreviewed seam or a direct R201-to-lake shortcut")
    other = (ROOT/MAIN_SOURCE).read_text("utf-8")
    need('LAKEFRONT,"E",0,"SINNOH_ROUTE_201","W",4,' in other and
         'a=(10+lane,2);b=(44+lane,43)' in other and
         'point(lake,(44+lane,42));point(LAKEFRONT,(10+lane,3))' in other,
         "source Lakefront lanes are missing")
    need(peer["lakefront_action_lanes"] == [
        {"outside":[3009,10+i,2],"inside":[3005,44+i,43],
         "inside_arrival":[3005,44+i,42],"outside_arrival":[3009,10+i,3]} for i in range(2)
    ],"Lake Verity lane offset or return direction drifted")
    s14 = read(DATA+"sinnoh-starters-s14.json")
    s13 = read(DATA+"sinnoh-intro-s13.json")
    g12 = read(DATA+"sinnoh-g12-native-handoff.json")
    ch06 = read(DATA+"sinnoh-twinleaf-events.json")
    s14_keys = {e["species"]:e["event_key"] for e in s14["balls"]}
    ch06_map = next(r for r in ch06["maps"] if r["symbol"] == MAP_SYMBOL[3005])
    ch06_balls = {e["species"]:e["key"] for e in ch06_map["events"] if e["kind"] == "starter_ball"}
    ch06_rowan = [e for e in ch06_map["events"] if e["key"] == "SN_NPC_ROWAN_BRIEFCASE"]
    need(s14_keys == p["species"] == ch06_balls == STARTERS and s14["grant_seed_level"] == 5 and
         s14["starter_selection_playable"] is s14["approved_for_install"] is False and
         s14["native_verified_starter_balls"] == 0 and s14["native_map_id"] is None and
         all(row["native_event_id"] is row["verified_position"] is row["verified_sprite"] is None
             and row["trigger"] == "action" and row["map_symbol"] == MAP_SYMBOL[3005] for row in s14["balls"]),
         "S14 event authority changed")
    story = {e["flag"]:e for e in s13["steps"]}
    need(len(ch06_rowan) == 1 and ch06_rowan[0]["handler"] == "rowan_briefcase" and
         ch06_rowan[0]["trigger"] == "action" and
         story["rowan_briefcase_seen"]["needs"] == ["barry_intro"] and
         story["starter_received"]["needs"] == ["rowan_briefcase_seen"] and
         story["barry_intro"]["map"] == MAP_SYMBOL[3003] and story["barry_intro"]["needs"] == ["mother_intro"] and
         story["mother_intro"]["map"] == MAP_SYMBOL[3001] and
         g12["completed_native_cases"] == 0 and g12["real_map_ids_and_events_verified"] is False and
         g12["can_install_live_game"] is False,
         "S13/G12 approval, ordering or gate changed")
    return p


def tile_grid(blob, dimensions, expect_class):
    need(blob.name == "Table","not an RPG table")
    data = blob.data
    need(len(data) >= 20,"short RPG table")
    dim,x,y,z,n = struct.unpack_from("<5I",data)
    need((dim,x,y,z) == (expect_class,*dimensions) and n == x*y*z and
         len(data) == 20+2*n,"Ruby Table dimensions disagree")
    return struct.unpack_from(f"<{n}H",data,20)


def walk_component(world,palette,seed,targets,*,forbidden=()):
    """Conservative static model: not a Game.exe pass or constructed route."""
    w,h = world["@width"],world["@height"]
    layer = w*h
    c = tile_grid(world["@data"],(w,h,3),3)
    t = palette["@passages"]
    size = struct.unpack_from("<I",t.data,4)[0]
    masks = tile_grid(t,(size,1,1),1)
    def walkable(p):
        x,y = p
        if not 0<=x<w or not 0<=y<h:
            return False
        idx = y*w+x
        tile = [c[idx+i*layer] for i in range(3) if c[idx+i*layer]]
        need(all(i<len(masks) for i in tile),"tile outside audited passage table")
        return tile and not any(masks[i]&15 for i in tile)
    need(bool(walkable(seed)) and seed not in forbidden,"seed is not a clean approach")
    queue = deque([seed])
    found = {seed}
    while queue:
        x,y = queue.popleft()
        for n in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if n not in found and n not in forbidden and walkable(n):
                found.add(n)
                queue.append(n)
    need(set(targets)<=found,"actual terrain lacks conservative connectivity")
    return found


def inspect_terrain_payload(payload, fingerprints):
    """Inspect verified SR04 scratch bytes supplied by a future owned runner.
    No upload, installing, selecting a sprite, generating a warp or emitting approval.
    """
    plan = audit_sources()
    def take(name):
        raw = payload[name]
        need(type(raw) is bytes and len(raw)>0 and sha256(raw).hexdigest() == fingerprints.get(name),
             "payload drift: "+name)
        return loads(raw)
    index = take("Data/MapInfos.rxdata")
    tiles = take("Data/Tilesets.rxdata")
    found = {}
    for sym,row in plan["map_crosswalk"].items():
        mid = row["id"]
        info = index[mid].attrs
        m = take(f"Data/Map{mid}.rxdata")
        a = m.attrs
        need(m.name == "RPG::Map" and info["@name"].decode("ascii") == row["title"] and
             [a["@width"],a["@height"]] == row["size"] and a["@events"] == {} and
             a["@encounter_list"] == [],"wrong mounted map or live event: "+sym)
        palette = tiles[a["@tileset_id"]].attrs
        need(palette["@tileset_name"].decode("ascii") == row["tileset"],
             "payload is J11C or another palette, not the exact MapID class: "+sym)
        found[mid] = (a,palette)
    connected = {}
    for mid,(a,palette) in found.items():
        coords = [tuple(xyz[1:]) for xyz in plan["candidate_only_anchors"].values() if xyz[0]==mid]
        for lane in plan["terrain_frontiers"]["lakefront_action_lanes"]:
            coords.extend(tuple(xyz[1:]) for xyz in lane.values() if xyz[0]==mid)
        if coords:
            connected[mid] = len(walk_component(a,palette,coords[0],coords))
    return {"maps":sorted(found),"model_connected_cells":connected,"compiled_events":0,
            "game_exe_verified":False,"approved_for_install":False}


if __name__ == "__main__":
    p = audit_sources()
    print(MARKER,"maps="+str(len(p["map_crosswalk"])),"source_anchors="+str(len(p["candidate_only_anchors"])),
          "gate=legacy_safe","events=0","native=0")
