"""Prepare the verified Nuvema/Bianca doorway for a disposable MapID source assembly.

The caller owns the candidate baseline and an exhaustive physical file inventory;
this module never opens a game installation, starts an engine or touches saves.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import argparse
import json
import re
from tempfile import TemporaryDirectory

from source_inventory import ROOT, loads, require, inspect_snapshot
from build_johto_events import EVENT_CLASSES, ruby
from stage import serialize
from un02_bianca_access import EXTERIOR_DOOR, EXTERIOR_RETURN, TRAVEL, facade
from un02_bianca_house_draft import ARRIVAL, DOOR, PLAYER_SCENE, FRLG_PINS, materialize_from_fr_lg
from un02_bianca_mount import (inspect, static_transfer_targets, unpack_source, touch,
                              passable_point, plain_read)
from unova_lab_windows_fieldwork import NAME, stage as stage_opening

NUVEMA, HOUSE, ROUTE2 = 4002, 4078, 4047
OPENING = set(range(4000, 4007))
INDEX, TILESETS = "Data/MapInfos.rxdata", "Data/Tilesets.rxdata"
TOWN = "Data/Map4002.rxdata"
HOME = "Data/Map4078.rxdata"
PALETTE_NAME = b"BlueUnovaBiancaInterior"
SOURCE_PNG = "Graphics/Tilesets/Interior general.png"
PALETTE_PATH = "Graphics/Tilesets/BlueUnovaBiancaInterior.png"
BUNDLE = {INDEX, TILESETS, TOWN, HOME}


def sha(raw):
    return sha256(raw).hexdigest()


def manifest_for(physical_ids):
    ids = tuple(sorted(physical_ids))
    require(ids and all(type(i) is int and 1<=i<=10000 for i in ids) and len(set(ids))==len(ids),
            "invalid physical MapID inventory")
    return {"expected_count":len(ids),"expected_ids":ids,"keys_sha256":sha(",".join(map(str,ids)).encode("ascii"))}


def enforce_world(actual_ids, manifest):
    actual = manifest_for(actual_ids)
    require(actual == manifest, "travel guard: stale count, checksum or incorrect exact ID set")
    return actual


def test_travel_guard():
    # Synthetic full-width count regression; the exact real proof uses the physical inputs.
    before = set(range(1,183)) | set(range(1000,1075)) | set(range(2000,2211)) | set(range(3000,3144))
    before |= OPENING | set(range(5000,5165)) | set(range(9000,9207))
    require(len(before)==991 and 9077 in before,"count-regression fixture drift")
    after = before | {HOUSE}
    plan = manifest_for(after)
    require(plan["expected_count"]==992 and OPENING|{9077} <= set(plan["expected_ids"]), "protected IDs changed")
    enforce_world(after,plan)
    for actual,expected in (
        (after,{**plan,"expected_count":991}),
        (after-{9077}|{8999},plan),
        (after-{4000}|{4047},plan),
        (before,plan),
    ):
        try:
            enforce_world(actual,expected)
        except ValueError:
            continue
        raise ValueError("stale/foreign travel index was accepted")
    return {"synthetic_only":True,"before":991,"after":992,"stale_or_wrong_worlds_rejected":4,
            "decades_9077_kept":True,"unova_4000_4006_kept":True}


def prepare(index, tilesets, town, *, files, claims, read_frlg):
    """Return four serialized Data buffers and a separate source-image requirement.

    files is the exact complete manifest of physical runtime files, case-sensitive
    canonical paths. claims includes all resolved static references and registry
    reservations. The baseline assembly still owns policy for variable/script IDs.
    """
    names = [x.casefold() for x in files]
    require(len(set(names)) == len(names), "ambiguous baseline paths")
    require(not {HOME.casefold(), PALETTE_PATH.casefold()} & set(names), "candidate file already exists")
    physical = {}
    for path in names:
        match = re.fullmatch(r"data/map([0-9]+)\.rxdata", path)
        if not match:
            continue
        n = int(match[1])
        require(n not in physical and f"data/map{n:03d}.rxdata" == path, "noncanonical physical map name")
        physical[n] = path
    idx = loads(index)
    require(type(idx) is dict and all(type(i) is int and v.name == "RPG::MapInfo" for i, v in idx.items())
            and idx.keys() == physical.keys() and OPENING == {n for n in idx if 4000 <= n < 5000},
            "index/physical maps differ or unexpected Unova occupancy")
    require(HOUSE not in claims, "4078 is already referenced or reserved")
    require({INDEX.casefold(),TILESETS.casefold(),TOWN.casefold()} <= set(names), "incomplete runtime manifest")
    old_tiles = loads(tilesets)
    require(type(old_tiles) is list and len(old_tiles)>1 and
            all(not t or t.attrs["@tileset_name"] != PALETTE_NAME for t in old_tiles), "invalid or occupied tileset table")
    nuvema = loads(town)
    prior = deepcopy(nuvema)
    original, edited = map(loads,facade(geometry=True))
    require(nuvema.name == "RPG::Map" and
            all(nuvema.attrs[k] == original.attrs[k] for k in ("@data","@width","@height")),
            "real Nuvema geometry differs from verified facade source")
    tid = nuvema.attrs["@tileset_id"]
    require(type(tid) is int and 0 < tid < len(old_tiles) and
            old_tiles[tid].attrs["@tileset_name"] == NAME.encode("ascii"), "Nuvema uses a different palette")
    events = nuvema.attrs["@events"]
    occupied = {(e.attrs["@x"],e.attrs["@y"]) for e in events.values()}
    require(not {EXTERIOR_DOOR,EXTERIOR_RETURN} & (occupied | TRAVEL), "existing event or agent overlaps passage")
    # A projected town with raw QA warps or extra unrelated doors is not trusted.
    expected = {(x["threshold"],x["destination"],x["arrival"]) for x in _source_doors()}
    actual = set()
    for e in events.values():
        for p in e.attrs["@pages"]:
            for c in p.attrs["@list"]:
                if c.attrs["@code"] != 201:
                    continue
                args = c.attrs["@parameters"]
                require(p.attrs["@trigger"]==1 and len(args)==6 and args[0]==0, "unexpected Nuvema transfer")
                actual.add(((e.attrs["@x"],e.attrs["@y"]),args[1],tuple(args[2:4])))
    require(actual == expected, "existing Nuvema door contract differs")
    nuvema.attrs["@data"] = edited.attrs["@data"]
    home = loads(materialize_from_fr_lg(read_frlg))
    frlg = loads(read_frlg(TILESETS))
    palette = deepcopy(frlg[home.attrs["@tileset_id"]])
    palette.attrs.update({"@id":len(old_tiles),"@name":PALETTE_NAME,"@tileset_name":PALETTE_NAME,
                          "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b""})
    tiles = old_tiles + [palette]
    home.attrs["@tileset_id"] = len(old_tiles)
    for world, points in ((nuvema,(EXTERIOR_DOOR,EXTERIOR_RETURN)), (home,(ARRIVAL,DOOR,PLAYER_SCENE))):
        for p in points:
            passable_point(world,tiles,*p)
    edges = []
    for world, src, origin, dst, landing, direction in (
        (nuvema,NUVEMA,EXTERIOR_DOOR,HOUSE,ARRIVAL,8),
        (home,HOUSE,DOOR,NUVEMA,EXTERIOR_RETURN,2),
    ):
        eid = touch(world,origin,dst,landing,direction)
        world.attrs["@events"][eid].attrs["@name"] = b"Casa da Bianca - porta"
        edges.append((src,eid,origin,dst,landing,direction))
    entry = ruby("RPG::MapInfo",name=b"Casa da Bianca",parent_id=NUVEMA,order=1+max(v.attrs["@order"] for v in idx.values()),
                 expanded=False,scroll_x=0,scroll_y=0)
    out = {INDEX:serialize({**idx,HOUSE:entry}),TILESETS:serialize(tiles),
           TOWN:serialize(nuvema,EVENT_CLASSES),HOME:serialize(home,EVENT_CLASSES)}
    for src,eid,origin,dst,landing,direction in edges:
        world = loads(out[f"Data/Map{src}.rxdata"])
        ev = world.attrs["@events"][eid]
        page, = ev.attrs["@pages"]
        jump, end = page.attrs["@list"]
        require((ev.attrs["@x"],ev.attrs["@y"])==origin and page.attrs["@trigger"]==1
                and jump.attrs["@code"]==201 and jump.attrs["@parameters"]==[0,dst,*landing,direction,0]
                and end.attrs["@code"]==0 and not page.attrs["@graphic"].attrs["@character_name"],
                "new event is not a plain reciprocal door")
    after = loads(out[TOWN]).attrs
    require(loads(out[INDEX]) == {**idx,HOUSE:entry}
            and loads(out[TILESETS])[:-1] == old_tiles
            and all(after[k] == v for k,v in prior.attrs.items() if k not in ("@data","@events"))
            and all(after["@events"][k] == v for k,v in prior.attrs["@events"].items())
            and len(loads(out[HOME]).attrs["@events"]) == 1 and set(out)==BUNDLE,
            "existing records changed")
    plan = manifest_for(physical.keys() | {HOUSE})
    enforce_world(loads(out[INDEX]),plan)
    return out, {
        "candidate_world_keys_sha256":plan["keys_sha256"],
        "baseline_maps":len(idx),"candidate_maps":len(idx)+1,
        "old_unova":[4000,4001,4002,4003,4004,4005,4006],"added":[HOUSE],
        "unchanged_non_unova":len(idx)-len(OPENING),"route_4047_mounted":False,
        "old_index_sha256":sha(index),"changed_sha256":{p:sha(b) for p,b in out.items()},
        "new_passages":edges,"new_scripts":0,"new_actor_sprites":0,"save_files_accessed":0,
        "asset":{"source_member":SOURCE_PNG,"target":PALETTE_PATH,"sha256":FRLG_PINS[SOURCE_PNG],
                 "bundled":False},
        "native_tested":False,"published":False,
    }


def _source_doors():
    from unova_original_opening import LINKS, NUVEMA as TOWN_SYMBOL
    from unova_lab_projection import SEQUENCE
    for edge in LINKS:
        for source,target in (edge, edge[::-1]):
            if source[0]==TOWN_SYMBOL:
                yield {"threshold":source[1],"destination":4000+SEQUENCE.index(target[0]),"arrival":target[2]}


def prove(stock, archive):
    inspect_snapshot()
    guard = test_travel_guard()
    donor = inspect(stock)  # Pinned clean Decades revision; validates 207 real maps + owner records + PBS.
    files_on_disk = {str(p.relative_to(stock)).replace("\\","/") for p in stock.rglob("*") if p.is_file() and ".git" not in p.parts}
    before = {p:sha(plain_read(stock/p)) for p in files_on_disk if re.fullmatch(r"Data/Map[0-9]+\.rxdata",p)}
    common = loads(plain_read(stock/"Data/CommonEvents.rxdata"))
    claims, variables = static_transfer_targets(e for e in common if e is not None)
    require(HOUSE not in claims, "4078 claimed by a real CommonEvent")
    with TemporaryDirectory() as temp:
        tmp = Path(temp)
        baseline, cfg = stage_opening(stock,tmp/"fixture")
        read = unpack_source(archive,tmp)
        all_files = files_on_disk | baseline.keys()
        sources = (baseline[INDEX],baseline[TILESETS],baseline[TOWN])
        out, receipt = prepare(*sources,files=all_files,claims=claims,read_frlg=read)
        require(out==prepare(*sources,files=all_files,claims=claims,read_frlg=read)[0], "nondeterministic overlay")
        for bad_files,bad_claims in (
            (all_files | {HOME},claims), (all_files | {PALETTE_PATH.lower()},claims),
            (all_files | {"Data/Map04078.rxdata"},claims),(all_files-{TOWN},claims),
            (all_files,claims | {HOUSE}),
        ):
            try:
                prepare(*sources,files=bad_files,claims=bad_claims,read_frlg=read)
            except ValueError:
                continue
            raise ValueError("collision/invalid baseline was not refused")
        require(len(before)==207 and len(cfg["doors"])==12 and len(out)==4
                and all(sha(plain_read(stock/p))==dg for p,dg in before.items()), "stock map files changed")
        require(all(plain_read(tmp/"fixture"/p)==raw for p,raw in baseline.items()), "opening stage changed")
    return {**receipt, "verified_original":donor, "baseline_kind":"real Decades + 7 authored UR03 fixture maps",
            "preserved_opening_doors":12,"rejected_collision_cases":5,"travel_guard_count_regression":guard,
            "common_event_variable_transfers":variables,"route_4047":"reference only, not mounted"}


def prove_combined(mounted, stock, frlg, scratch):
    """Second pass: existing combined 990-map world, no gated 991 prologue factory."""
    from unova_opening_stage import other_claims
    from un02_bianca_mount import pbs_mentions_candidate
    mounted = mounted.resolve(strict=True)
    scratch = scratch.resolve(strict=True)
    require(mounted.is_dir() and scratch.is_dir() and mounted != scratch and not mounted.is_relative_to(scratch),
            "combined source and output scratch must be separate")
    physical = {}
    for p in (mounted/"Data").glob("Map*.rxdata"):
        if re.fullmatch(r"Map\d+\.rxdata",p.name):
            require(not p.is_symlink(), "redirected MapID file")
            physical[int(p.name[3:-7])] = p
    index = plain_read(mounted/INDEX)
    tiles = plain_read(mounted/TILESETS)
    idx = loads(index)
    require(len(physical)==len(idx)==990 and idx.keys()==physical.keys() and
            9077 in idx and 1074 not in idx, "not the authenticated combined 990-map pre-prologue stage")
    require(not pbs_mentions_candidate(stock), "stock declarative reference already owns 4078")
    claims = other_claims(stock)
    if all((mounted/"Data"/n).is_file() for n in
           ("CommonEvents.rxdata","System.rxdata","map_connections.dat","map_metadata.dat","metadata.dat")):
        claims |= other_claims(mounted)
    claims.add(ROUTE2)
    variables = 0
    digests = {}
    for mid, p in sorted(physical.items()):
        raw = plain_read(p)
        world = loads(raw)
        require(world.name=="RPG::Map" and type(world.attrs["@events"]) is dict, "bad combined MapID data")
        targets,n = static_transfer_targets(page for e in world.attrs["@events"].values() for page in e.attrs["@pages"])
        claims |= targets
        variables += n
        digests[mid] = sha(raw)
    names = [p.relative_to(mounted).as_posix() for p in physical.values()]
    names += [INDEX,TILESETS]
    names += [p.relative_to(mounted).as_posix() for p in (mounted/"Graphics"/"Tilesets").glob("*")]
    read_frlg = lambda rel: plain_read(frlg/rel)
    out, receipt = prepare(index,tiles,plain_read(physical[NUVEMA]),files=names,claims=claims,read_frlg=read_frlg)
    require(set(out)==BUNDLE and receipt["candidate_maps"]==991 and receipt["unchanged_non_unova"]==983,
            "unexpected combined overlay extent")
    stage = scratch/"unova-mapid-4078-detached"
    stage.mkdir()
    for rel, data in out.items():
        path = stage/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as file:
            file.write(data)
    physical_after = set(physical) | {int(p.name[3:-7]) for p in (stage/"Data").glob("Map[0-9]*.rxdata")}
    policy = manifest_for(physical_after)
    projected = loads(plain_read(stage/INDEX))
    enforce_world(projected,policy)
    require(all(projected[i]==row for i,row in idx.items()) and sha(plain_read(physical[9077]))==digests[9077]
            and all(sha(plain_read(p))==digests[i] for i,p in physical.items())
            and plain_read(mounted/INDEX)==index and plain_read(mounted/TILESETS)==tiles,
            "verified base bytes changed across the detached overlay")
    # Compare the complete effective inventory: only Nuvema is updated among old maps.
    require(all(sha(plain_read(stage/"Data"/p.name if (stage/"Data"/p.name).is_file() else p))==digests[i]
                for i,p in physical.items() if i!=NUVEMA), "an unrelated map was overwritten in the effective overlay")
    return {**receipt,"baseline_kind":"authenticated real 990-map source before Elm prologue",
            "preserved_original_index_entries":len(idx),"preserved_existing_rxdata_maps":len(idx)-1,
            "decades_9077_sha256":digests[9077],"combined_variable_transfers_not_certified":variables,
            "unresolved_compiled_ruby_destinations":True,"runtime_travel_guard_modified":False,
            "combined_991_before_elm_not_release":True}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stock",type=Path)
    parser.add_argument("archive",type=Path)
    args=parser.parse_args()
    print("UNOVA_MAPID_BIANCA_SOURCE_ONLY_PASS",json.dumps(prove(args.stock,args.archive),sort_keys=True))
