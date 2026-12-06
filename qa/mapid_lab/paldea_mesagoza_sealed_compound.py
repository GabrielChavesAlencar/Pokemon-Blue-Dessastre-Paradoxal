"""A04y · Compose Mesagoza and all four neighboring approach terrains without linking them."""
from hashlib import sha256

import paldea_academy_foyer as academy
import paldea_area_one as south
import paldea_area_three as east
import paldea_area_two as west
import paldea_cabo_poco as cabo
import paldea_mesagoza as city

MARKER="MAPID_PALDEA_A04Y_CITY_TERRAINS_FOUR_RECIPROCAL_SEALS_OK"
INDEX="Data/MapInfos.rxdata"
IDS={8002,8012,8013,8014,8031}
VECTORS={(0,1):2,(-1,0):4,(1,0):6,(0,-1):8}
REVERSE={2:8,4:6,6:4,8:2}
SOURCE_PINS={
    8002:"b2c7b134a8134ddbd0f5ab7bc25982633b4e76c1571b573e0256d4b864ad7c34",
    8012:"4193f2da006d8e75637568c2b47090e5fe70c9e2523afe86dd059dc29fcf8fd0",
    8013:"1de6432d173b96768523e11386bd841f97cfe5684b1ad680c47a8f7873fbebe2",
    8014:"bf74e6ffd167a88299f1ebe086997531182169a2656969321c9996fe28b4a582",
    8031:"ad20833f580400b63377c7aa035ddc3b60b9e4749e68d707ffdecff96a7a5b4b",
}
PHYSICAL_PENDING={
    "south_gate":"exact_native_battle_completion_without_blackout_then_owned_roundtrip",
    "west_gate":"academy_treasure_hunt_and_native_two_way_trip",
    "east_gate":"academy_treasure_hunt_and_native_two_way_trip",
    "academy_front":"north_stair_walk_then_native_foyer_roundtrip",
}


def facing(at,cap):
    offset=cap[0]-at[0],cap[1]-at[1]
    cabo.need(offset in VECTORS,"endpoint is not adjacent to its cap")
    return VECTORS[offset]


def endpoints():
    s=tuple(tuple(x) for x in south.EDGES["mesagoza_south_gate"][:2])
    w=west.ENDS["mesagoza_west_gate"][:2]
    e=east.EDGES["mesagoza_east_gate"][:2]
    a=academy.LANDMARKS["entrance_approach"],academy.DOOR
    neighbors={8012:(*s,south.EDGES["mesagoza_south_gate"][2]),
               8013:(*w,west.ENDS["mesagoza_west_gate"][2]),
               8014:(*e,east.EDGES["mesagoza_east_gate"][2]),
               8031:(*a,academy.CITY_KEY)}
    cabo.need(len(city.BOUNDARIES)==4 and set(neighbors)==IDS-{city.ID},"city frontier inventory changed")
    results=[]
    for role,at,cap,owner,ident in city.BOUNDARIES:
        back,far,target=neighbors[ident]
        cabo.need(target==city.KEY and ident in IDS and ident!=city.ID,"non-Mesagoza reciprocal endpoint")
        one,two=facing(at,cap),facing(back,far)
        cabo.need(one==REVERSE[two],"the two gates do not face one another")
        results.append({
            "role":role,"city":{"id":city.ID,"owner":city.KEY,"approach":list(at),"cap":list(cap),"toward":one,
                                "retreat":two},
            "neighbor":{"id":ident,"owner":owner,"approach":list(back),"cap":list(far),"toward":two,"retreat":one},
            "state":"closed","required_native_proof":PHYSICAL_PENDING[role],
        })
    return results


def validate_contract(doc,registry,catalog,city_spec):
    cabo.need(doc=={"schema":"blue-paldea-a04y-city-sealed-layout-v1","mode":"detached_source_only",
                    "pairs":endpoints(),"active_transfers":0,"native_promoted":False,
                    "source_map_sha256":{str(k):v for k,v in SOURCE_PINS.items()}},
              "altered city gate ownership, authorization or source hashes")
    city.validate_layout(city_spec)
    city.own_slot(registry,catalog)
    south.ownership(registry,catalog)
    west.ownership(registry,catalog)
    east.own(registry,catalog)
    academy.ownership(registry,catalog)


def proof(read,registry,catalog,city_spec,south_spec,doc):
    validate_contract(doc,registry,catalog,city_spec)
    old_raw=read(INDEX)
    old=cabo.loads(old_raw)
    cabo.need(not IDS & old.keys(),"a candidate map ID already exists")
    seen={INDEX:old_raw}
    stages=(
        (city.ID,lambda get: city.prepare(get,"source",city_spec,registry,catalog)),
        (south.ID,lambda get: south.prepare(get,"source",south_spec,registry,catalog)),
        (west.ID,lambda get: west.prepare(get,"source",registry,catalog)),
        (east.ID,lambda get: east.prepare(get,"source",registry,catalog)),
        (academy.ID,lambda get: academy.prepare(get,registry,catalog)),
    )
    for ident,build in stages:
        key=f"Data/Map{ident:03d}.rxdata"
        files,receipt=build(lambda p: seen[p] if p in seen else read(p))
        cabo.need(set(files)=={INDEX,key} and key not in seen and
                  sha256(files[key]).hexdigest()==receipt["map_sha256"]==SOURCE_PINS[ident],
                  "new map identity or terrain bytes conflict with an audited phase")
        data=cabo.loads(files[key]).attrs
        cabo.need(data["@events"]=={} and not data["@encounter_list"] and not data["@autoplay_bgm"] and
                  not data["@autoplay_bgs"],"scene or service was attached to a terrain-only candidate")
        seen.update(files)
    final=cabo.loads(seen[INDEX])
    cabo.need(set(final)==set(old)|IDS and all(old[k]==final[k] for k in old) and read(INDEX)==old_raw,
              "detached composition changed an existing map record")
    return {
        "marker":MARKER,"maps":sorted(IDS),"preserved_index_records":len(old),"candidate_index_records":len(final),
        "candidate_index_sha256":sha256(seen[INDEX]).hexdigest(),"palettes":["Museum interior","Outside"],
        "closed_reciprocal_pairs":len(doc["pairs"]),"active_transfers":0,
        "scene_events":0,"physical_files_written":0,"native_gameplay_tested":False,
    }
