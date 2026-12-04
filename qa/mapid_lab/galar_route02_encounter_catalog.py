"""Cross-checked QA catalog; no runtime, PBS emission, image or map writes."""
from collections import deque
from hashlib import sha1,sha256
import argparse
import json
import re
from pathlib import Path

from galar_route02 import HERE, ID, MARKS, SIZE, geometry, validate_ids

DATA=HERE/"galar_route02_encounter_source.json"
LAYOUT=HERE/"galar_route02_layout.json"
FACT_DIGEST="1b8e6ef38964ea084edfb2402d72b5d1da658ba4644ed1348499467dcbb9cb89"
SOURCE_REVISION="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
SPECIES_BLOB="039f1ec8e19aa0cd3328793ffeaf83a68ca9baef"
FORMS_BLOB="b703f11f190adf4dbf0aaf63e407a736fd77425f"
MARKER="MAPID_GALAR_B02A_R02_ENCOUNTER_CATALOG_ONLY_OK"
PROFILES={"main_visible","main_hidden","main_fishing","main_curry",
          "lake_water","shore_visible","shore_hidden","shore_fishing","shore_curry"}
VERSIONS=("sword","shield")
SECTIONS=re.compile(r"^\[([A-Z0-9_]+)(?:,(\d+))?\]\s*$",re.M)


def need(ok,why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(json.dumps(data,sort_keys=True,separators=(",",":")).encode("ascii")).hexdigest()


def source_catalog(data):
    need(data["map_id"]==ID and data["blue_unified_exclusives_policy"] is None and
         data["source_variants_separate"] is True and data["pbs_emit"] is False and
         data["spawns_active"] is data["native_verified"] is data["installed"] is False,
         "a reference-only route has been promoted")
    records=data["profiles"]
    need(records.keys()==PROFILES,"unexpected Sword/Shield profiles")
    for name,row in records.items():
        need(row["units"] in ("percent","hundredth_percent") and
             row["weather_condition"] is row["time_condition"] is None
             and 1<=row["levels"][0]<=row["levels"][1]<=100,"invented time/weather or level")
        total=100 if row["units"]=="percent" else (9999 if name=="shore_curry" else 10000)
        for edition in VERSIONS:
            need(all(type(p) is int and p>0 and type(f) is int and f>=0 and
                     re.fullmatch(r"[A-Z0-9_]+",s) for s,f,p in row[edition]) and
                 sum(p for _,_,p in row[edition])==total,"wrong source distribution "+name)
        if name in ("main_hidden","shore_hidden","main_curry","shore_curry"):
            need(all(s!="LOTAD" for s,_,_ in row["sword"]) and
                 all(s!="SEEDOT" for s,_,_ in row["shield"]) and
                 [("LOTAD" if s=="SEEDOT" else s,f,p) for s,f,p in row["sword"]]==
                 [tuple(x) for x in row["shield"]],"mixed version exclusives")
        else:
            need(row["sword"]==row["shield"],"nonvariant pool diverged by edition")
    need(all(x["coordinates"] is None and x["respawn"] is False for x in data["wanderers"]),
         "wanderer received guessed coordinates or respawn")
    need(digest(data)==FACT_DIGEST,"cross-checked data drifted, do not reinterpret rates")
    return records


def neighbors(x,y):
    return ((x-1,y),(x+1,y),(x,y-1),(x,y+1))


def connected(seed,allowed):
    need(seed in allowed,"polygon seed must be an existing cell")
    result={seed}
    q=deque([seed])
    while q:
        x,y=q.popleft()
        for n in neighbors(x,y):
            if n in allowed and n not in result:
                result.add(n)
                q.append(n)
    return result


def spans(cells):
    # Zero-based X/Y and exclusive right edge, restricted to exactly the
    # existing 3-layer RPG::Map grid. Holes never become bounding boxes.
    out=[]
    for y in sorted({y for x,y in cells}):
        xs=sorted(x for x,yy in cells if yy==y)
        for x in xs:
            if out and out[-1][0]==y and out[-1][2]==x:
                out[-1][2]=x+1
            else:
                out.append([y,x,x+1])
    return out


def decode(rows):
    w,h=SIZE
    result=set()
    for y,a,b in rows:
        need(0<=y<h and 0<=a<b<=w and all((x,y) not in result for x in range(a,b)),
             "overlapping or out-of-bounds native-grid spans")
        result.update((x,y) for x in range(a,b))
    return result


def zone_rows(layout):
    _,by=geometry(layout)
    dry=set.union(*(by[c] for c in ".PHQGIO"))
    main=connected(tuple(MARKS["wedgehurst_approach"]),dry)
    need(by["G"]<=main and len(by["G"])==181,"unapproved change to authored main grass")
    uncovered=set(by["G"])
    groups=[]
    def add(key,cells,profile_ids,hold):
        rows=spans(cells)
        need(decode(rows)==cells,"zone does not roundtrip to exact R02 cells")
        groups.append({"zone":key,"spans":rows,"area":len(cells),
                       "profiles":profile_ids,"activation_hold":hold,"spawn_enabled":False})
    while uncovered:
        x,y=min(uncovered,key=lambda p:(p[1],p[0]))
        region=connected((x,y),uncovered)
        uncovered-=region
        add(f"main_grass_{x:02d}_{y:02d}",region,["main_visible","main_hidden"],
            "campaign_and_native_encounter_provider_unverified")
    north={p for p in by["W"] if p[1]<min(y for _,y in by["H"])}
    south=by["W"]-north
    add("north_lake_water",north,["lake_water"],"rotom_water_mode_disabled")
    add("northwest_shore",by["O"],["shore_visible","shore_hidden"],
        "isolated_water_access_and_grass_not_authored")
    add("lake_island",by["I"],[],"isolated_not_a_random_encounter_pool")
    add("south_channel",south,[],"scope_unresolved_no_source_spawn_mapping")
    seen=set()
    for z in groups:
        cells=decode(z["spans"])
        need(not seen&cells and not cells&(by["P"]|by["H"]|by["Q"]|by["B"]|by["M"]|by["F"]),
             "zone overlaps authored path, bridge, court, borders, doors or another zone")
        seen|=cells
        if not z["zone"].startswith("main_grass_"):
            need(not main&cells,"an optional zone reached by dry movement")
    need(seen==by["G"]|by["O"]|by["I"]|by["W"],"uncovered visual zone")
    return groups


def load_pin(path,expected):
    raw=path.read_bytes()
    need(0<len(raw)<=3_000_000 and
         sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest()==expected,
         "not the exact Decades PBS input")
    return raw.decode("utf-8-sig")


def installed_definitions(profiles,wanderers,base,forms):
    stock={(s,int(n or "0")) for s,n in SECTIONS.findall(load_pin(base,SPECIES_BLOB))}
    extra=load_pin(forms,FORMS_BLOB)
    form_entries={(s,int(n)) for s,n in SECTIONS.findall(extra) if n}
    need(re.search(r"^\[ZIGZAGOON,1\]\s*\nFormName\s*=\s*Galarian\s*$",extra,re.M),
         "Galar Zigzagoon form not verified in the exact catalog")
    seen={(s,f) for row in profiles.values() for edition in VERSIONS for s,f,_ in row[edition]}
    seen|={(w["name"],w["form"]) for w in wanderers}
    need(all((s,0) in stock and (f==0 or (s,f) in form_entries) for s,f in seen),
         "unreviewed base species/form: "+str(sorted(seen-stock-form_entries)))
    return sorted(seen)


def read(name):
    return json.loads((HERE/name).read_bytes())


def run(base,forms,output):
    validate_ids(read("extended_registry.json"),read("galar_lab_candidate.json"))
    data=json.loads(DATA.read_bytes())
    profiles=source_catalog(data)
    zones=zone_rows(json.loads(LAYOUT.read_bytes()))
    available=installed_definitions(profiles,data["wanderers"],base,forms)
    result={"marker":MARKER,"map_id":ID,"layout_size":list(SIZE),"catalog_grade":"source_crosschecked_not_runtime",
            "native_grid_units":"[y, x_start_inclusive, x_end_exclusive]","source_catalog_digest":FACT_DIGEST,
            "source_catalog":data,"zone_masks":zones,"source_definitions_available":available,
            "native_map_or_spawns_verified":False,"pbs_written":False,"maps_written":0,"installation_approval":False}
    with output.open("x",encoding="utf8") as f:
        json.dump(result,f,indent=2,sort_keys=True);f.write("\n")
    land=sum(z["area"] for z in zones if z["zone"].startswith("main_grass_"))
    print(MARKER,f"profiles={len(profiles)} zones={len(zones)} authored_grass={land} variants=2 stock_species_forms={len(available)} runtime=0 installed=0")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description="Only audit R02 encounter-source metadata and native-grid masks")
    for k in ("pokemon","forms","output"):
        parser.add_argument(k,type=Path)
    a=parser.parse_args()
    run(a.pokemon,a.forms,a.output)
