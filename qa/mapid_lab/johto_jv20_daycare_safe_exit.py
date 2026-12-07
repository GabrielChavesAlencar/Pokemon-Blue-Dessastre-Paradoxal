"""Detached, exact-source test for the legacy Route 34 Day Care exit landing."""
from hashlib import sha1, sha256
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
from types import ModuleType

ROOT = Path(__file__).resolve().parents[2]
BRANCH = "qa/mapid-johto-jv20-daycare-safe-exit"
LEGACY = "45072d46681c3a55f53237a329f0972f327d19b2"
DAYCARE_BLOB = "e4e24fc8fb1e54c74cce0ef0173543932c0f702d"
FLOOR_BLOB = "dba0ca07c369d1cb7c876672cc514d162592777b"
MAP = "Data/Map113.rxdata"
TEMPLATE = "Data/Map091.rxdata"
PALETTES = "Data/Tilesets.rxdata"

def need(test, message):
    if not test:
        raise ValueError(message)

def sha(blob):
    return sha256(blob).hexdigest()

def git_blob(blob):
    return sha1(b"blob " + str(len(blob)).encode() + b"\0" + blob).hexdigest()

def source_parts(cache):
    from qa.unified_campaign import johto_author_geometry as geom
    from qa.unified_campaign import johto_author_source as source
    archive=source.acquire(cache)
    seven=Path(shutil.which("7z")).resolve(strict=True)
    selected={key:geom.reviewed()[key] for key in (MAP,TEMPLATE,PALETTES)}
    return geom.checked_stream(geom.sevenzip_reader(seven,archive,[geom.ROOT+"/"+key for key in selected]),selected)

def candidate_module(original_path, cache):
    import subprocess
    from tempfile import TemporaryDirectory
    change=(ROOT/"qa/mapid_lab/johto_jv20_daycare_landing_guard.patch").resolve(strict=True)
    with TemporaryDirectory(prefix="jv20-patch-",dir=cache) as dest:
        stage=Path(dest)
        copied=stage/"scripts/regions/johto_authored_day_care.py"
        copied.parent.mkdir(parents=True)
        shutil.copyfile(original_path,copied)
        subprocess.run(["git","apply","--check","--whitespace=error",str(change)],cwd=stage,check=True)
        subprocess.run(["git","apply","--whitespace=error",str(change)],cwd=stage,check=True)
        need([p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file()]==
             ["scripts/regions/johto_authored_day_care.py"],"patch candidate touched another file")
        unit=copied.read_bytes()
    need(git_blob(original_path.read_bytes())==DAYCARE_BLOB,"original file changed")
    module=ModuleType("johto_authored_daycare_review_only")
    exec(compile(unit,str(original_path), "exec"),module.__dict__)
    return module, sha(unit)


def only_cmd(result, name):
    from server.ruby_marshal import text
    room=next(iter(result["maps"].values()))
    found=[e for e in room.attrs["@events"].values() if text(e.attrs["@name"])==name]
    need(len(found)==1,"missing or duplicate Day Care exit")
    event=found[0]
    pg,=event.attrs["@pages"]
    cmd,terminal=pg.attrs["@list"]
    need(pg.attrs["@trigger"]==1 and cmd.attrs["@code"]==201 and terminal.attrs["@code"]==0,
         "not the exact existing two-op touch exit")
    return cmd.attrs["@parameters"]

def load_legacy(legacy):
    import subprocess
    need(subprocess.check_output(["git","-C",str(legacy),"rev-parse","HEAD"],text=True).strip()==LEGACY,
         "legacy source does not match audited commit")
    path=legacy/"scripts/regions"
    original=path/"johto_authored_day_care.py"
    need(git_blob(original.read_bytes())==DAYCARE_BLOB and
         git_blob((path/"johto_national_park.py").read_bytes())==FLOOR_BLOB,"audited builder/validator changed")
    sys.path.insert(0,str(path))
    import johto_authored_day_care as daycare
    import johto_authored_ilex as ilex_builder
    import johto_route34 as route_builder
    from johto_authored_well import TownLanding
    from build_johto_elm_lab_v1 import table_values
    from johto_national_park import _floor
    need(Path(daycare.__file__).resolve()==original.resolve(),"wrong Day Care module path")
    return original,daycare,ilex_builder,route_builder,TownLanding,table_values,_floor

def audit(cache,legacy):
    from server.ruby_marshal import loads
    source_parts_legacy = load_legacy(legacy)
    table_values = source_parts_legacy[5]
    exact=source_parts(cache)
    inventory=json.loads((ROOT/"qa/mapid_lab/johto_lab_candidate.json").read_text("utf-8"))
    rows=[r for r in inventory["maps"] if r["source_id"]==113]
    need(len(rows)==1 and (rows[0]["id"],rows[0]["title"],rows[0]["tileset"],rows[0]["sha256"])
          ==(1001,"Route 34",23,sha(exact[MAP])),"exact author route/MapID reservation drift")
    route,room,tiles=(loads(exact[key]) for key in (MAP,TEMPLATE,PALETTES))
    need(route.attrs["@tileset_id"]==23 and room.attrs["@tileset_id"]==22 and not route.attrs["@events"],
         "expected unmodified source rooms, not a known Day Care door")
    tile=tiles[23]
    w,h,_=table_values(route.attrs["@data"].data,3)[0]
    values=table_values(route.attrs["@data"].data,3)[1]
    arrays=tuple(table_values(tile.attrs[field].data,1)[1]
                 for field in ("@passages","@priorities","@terrain_tags"))
    signatures=tuple(zip(*arrays,strict=True))
    def around(x,y):
        return [(x-1,y),(x+1,y),(x,y-1),(x,y+1)]
    def stack(x,y):
        return tuple(values[y*w+x+z*w*h] for z in range(3))
    def flat(x,y):
        t=stack(x,y)
        return t[0]>0 and signatures[t[0]][1]==0 and all(signatures[k]==(0,0,0) for k in t if k)
    open_points=[]
    blocked_points=[]
    restricted_points=[]
    for y in range(3,h-3):
        for x in range(3,w-3):
            data=stack(x,y)
            if flat(x,y):
                open_points.append((x,y,data[0]))
            shown=next((k for k in reversed(data) if k),0)
            # The top visible ordinary terrain tile blocks every direction
            # before the engine can fall through to the underlying grass.
            if data[0] and shown and signatures[shown][0]&15==15 and signatures[shown][2]==0:
                blocked_points.append((x,y,shown))
            if data[0] and shown and signatures[shown][0]&15 in (1,2,4,8) and signatures[shown][2]==0:
                restricted_points.append((x,y,shown))
    print("JOHTO_JV20_NATIVE_DIRECTIONAL_CONTROLS",len(restricted_points),flush=True)
    print("JOHTO_JV20_EXACT_CONTROL_COUNTS",len(open_points),len(blocked_points),flush=True)
    need(open_points and blocked_points and restricted_points,"No independently certain positive/negative on exact Route 34")
    near_center=lambda p: (abs(2*p[0]-w)+abs(2*p[1]-h),p)
    dry=min(open_points,key=near_center)
    blocked=min(blocked_points,key=near_center)
    restricted=min(restricted_points,key=near_center)
    result=exercise(cache,source_parts_legacy,route,room,tiles,dry,blocked,restricted)
    return dict(route_author_id=113,mapid_preview=1001,legacy_fixture_id=634,source_sha256=sha(exact[MAP]),
                room_size=[w,h],native_plain_control=list(dry),closed_in_bounds_fixture=list(blocked),
                native_directional_control=list(restricted),native_directional_tuple=list(signatures[restricted[2]]),
                blocked_tuple=list(signatures[blocked[2]]),**result)

def exercise(cache,legacy_modules,route,room,tiles,dry,blocked,restricted):
    original,daycare,ilex_builder,route_builder,TownLanding,table_values,_floor=legacy_modules
    # The next fixture uses the actual source builder and exact cave palette.
    # Only the ID reservations/actor group are synthetic; nothing is installed.
    cave=tiles[22]
    _,passage=table_values(cave.attrs["@passages"].data,1)
    _,priority=table_values(cave.attrs["@priorities"].data,1)
    floors=[k for k in range(384,min(len(passage),len(priority))) if passage[k]&15==0 and priority[k]==0]
    walls=[k for k in range(384,min(len(passage),len(priority))) if passage[k]&15==15]
    need(len(floors)>=2 and walls,"exact cave template cannot produce in-memory fixture")
    floor,twig=floors[:2]; wall=walls[0]
    sprites=frozenset(("QA_DaycareClerk","QA_IlexWoodcutter","QA_IlexBird","QA_IlexTree"))
    proof_ilex=ilex_builder.build(template=room,tileset=cave,floor=floor,wall=wall,twig_tile=twig,
        reserved_binding={ilex_builder.SYMBOL:980},occupied_ids=frozenset({603,634}),
        azalea_return=TownLanding(603,1,1),route34_return=TownLanding(634,*dry[:2]),
        woodcutter_sprite="QA_IlexWoodcutter",bird_sprite="QA_IlexBird",tree_sprite="QA_IlexTree",
        installed_character_names=sprites)
    common=dict(template=room,tileset=cave,floor=floor,wall=wall,
        stage_row={"symbol":route_builder.ROUTE34_SYMBOL,"source_id":113,"destination_id":634},
        route34=route,ilex=proof_ilex,reserved_binding={daycare.SYMBOL:981},occupied_ids=frozenset({603,634,980}),
        clerk_sprite="QA_DaycareClerk",installed_character_names=sprites)
    yes=TownLanding(634,*dry[:2])
    _floor(route,tiles,dry[:2])
    guarded,candidate_sha=candidate_module(original,cache)
    for negative in (blocked,restricted):
        no=TownLanding(634,*negative[:2])
        baseline_bad=daycare.build(**common,route34_return=no)
        got=only_cmd(baseline_bad,"JH_ROUTE34_DAY_CARE_EXIT")
        need(got[:5]==[0,634,*negative[:2],2],"legacy source no longer emits the obstructed return")
        try:
            guarded.build(**common,route34_return=no,route34_tilesets=tiles)
        except ValueError as e:
            need("sem bloqueio direcional" in str(e),"wrong reason for refused landing")
        else:
            raise ValueError("Obstructed authored return accepted by candidate")
    stable=daycare.build(**common,route34_return=yes)
    guard_stable=guarded.build(**common,route34_return=yes,route34_tilesets=tiles)
    from build_johto_events import EVENT_CLASSES
    from stage import serialize
    orig_bytes=serialize(next(iter(stable["maps"].values())),EVENT_CLASSES)
    changed_bytes=serialize(next(iter(guard_stable["maps"].values())),EVENT_CLASSES)
    need(stable==guard_stable and orig_bytes==changed_bytes and
         only_cmd(guard_stable,"JH_ROUTE34_DAY_CARE_EXIT")[:5]==
         [0,634,*dry[:2],2],"guard mutates legitimate transfer/room or rejects dry control")
    return dict(dry_room_rxdata_sha256=sha(orig_bytes),
                detached_patched_source_sha256=candidate_sha,old_emits_blocked_201=True,
                old_emits_directional_201=True,candidate_refuses_blocked_201=True,
                candidate_refuses_directional_201=True,dry_control_identical=True,
                entrance_coordinates_selected=False,events_installed=0,
                maps_registered=0,game_opened=False,legacy_versions_changed=False)

def deterministic_patch_smoke(cache,legacy):
    """Exact application/guard, synthetic geometry only; zero author downloads."""
    import struct
    from server.ruby_marshal import RubyData, RubyObject
    def cube(w,h,cells):
        return RubyData("Table", struct.pack("<5I",3,w,h,3,len(cells)) +
                        struct.pack(f"<{len(cells)}H",*cells))
    def vector(cells):
        return RubyData("Table", struct.pack("<5I",1,len(cells),1,1,len(cells)) +
                        struct.pack(f"<{len(cells)}H",*cells))
    def template(tid,cells):
        return RubyObject("RPG::Map", { "@width": 9, "@height": 9,
            "@tileset_id": tid, "@events": {}, "@data": cube(9,9,cells)})
    p=[0]*400; p[386]=15; p[387]=2
    priorities=[0]*400; priorities[0]=5; priorities[386]=4
    tiles=[None]*24
    for tid in (22,23):
        tiles[tid]=RubyObject("RPG::Tileset", {"@id":tid,"@passages":vector(p),
            "@priorities":vector(priorities),"@terrain_tags":vector([0]*400)})
    floor=[384]*81 + [0]*162
    route=floor[:]
    route[4*9+2]=386
    route[4*9+3+81]=387
    report=exercise(cache,load_legacy(legacy),template(23,route),template(22,floor),
                    tiles,(4,4,384),(2,4,386),(3,4,387))
    return dict(synthetic_geometry=True,native_masks_from_archive=False,blocked_mask=15,
                directional_mask=2,dry_mask=0,**report)

if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("cache",type=Path)
    parser.add_argument("legacy",type=Path)
    parser.add_argument("--patch-only",action="store_true")
    args=parser.parse_args()
    cache,legacy=(x.resolve(strict=True) for x in (args.cache,args.legacy))
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
          "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF")=="refs/heads/"+BRANCH and cache.is_relative_to(temp) and cache!=temp and
         not any(cache.iterdir()),"requires same-repo disposable GitHub Linux worker")
    if args.patch_only:
        print("JOHTO_JV20_DAYCARE_DETACHED_PATCH_SMOKE_OK "+
              json.dumps(deterministic_patch_smoke(cache,legacy),sort_keys=True),flush=True)
    else:
        print("JOHTO_JV20_DAYCARE_LANDING_PATCH_EXACT_OK "+
              json.dumps(audit(cache,legacy),sort_keys=True),flush=True)
