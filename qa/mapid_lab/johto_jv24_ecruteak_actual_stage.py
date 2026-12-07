"""Read the exact Johto author preview path, not a mocked Ruby item test.

The pinned MapID source path stages original geometry then adds only the owned
New Bark and Route 29 opening. Inspect its exact outputs for applicability of
JV23 without mounting any plugin, executing Game.exe, or touching a save.
"""
import ast
from hashlib import sha1, sha256
import json
from pathlib import Path
import shutil
import sys

from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_author_source as source
from server.ruby_marshal import loads, text

ROOT=Path(__file__).resolve().parents[2]
CORE="4259be61ba7efaca4a01e0e9033450122eec4a25"
MAIN="11f8c81700e617dc778f5730cd1f686ac5196dfb"
PATCH="6492247e195b9e9df5f8c2c49e60491395bc032d"
OLD="8c30b2184529deebe449ef09c6943c57249f748a"
NEW="61fca0b0882024a231372737fbc38c6e8c05c577"
SRC="scripts/regions/JohtoEcruteak.rb"
THEATER="JOHTO_ECRUTEAK_DANCE_THEATER"
NEEDLES=("johtoecruteak","blue_johto_dance_rocket","ecruteak-surf-ready","ecruteak-ready")
PKG="scripts/mapid_windows/physical_prologue_package.py"
PATHS=("scripts/mapid_windows/CompileGeography.rb","scripts/mapid_windows/runtime_prepare.py",
       "scripts/regions/johto_elm_mapid_prepare.py","qa/mapid_lab/physical_prologue_baseline.py")


def require(ok,message):
    if not ok:
        raise ValueError(message)


def blob(raw):
    return sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()


def assign(path,name):
    found=[v.value for v in ast.parse((ROOT/path).read_text()).body if isinstance(v,ast.Assign) and
           len(v.targets)==1 and isinstance(v.targets[0],ast.Name) and v.targets[0].id==name]
    require(len(found)==1,"recipe allowlist must be explicitly reviewed")
    return found[0]


def plan_mount_boundary(main_src,patched_src):
    old=(ROOT/SRC).read_bytes()
    require(blob(old)==blob(main_src.read_bytes())==OLD and blob(patched_src.read_bytes())==NEW,
            "JV23 source preimage no longer matches main and MapID core")
    require(b"GameData::Item.try_get(SURF_MACHINE)" in patched_src.read_bytes() and
            b"item.move == :SURF" in patched_src.read_bytes(),"unexpected detached patch")
    scoped=json.loads((ROOT/"data/regions/johto-phase08.json").read_text())
    require(scoped["status"]=="SPECIFICATION_ONLY_NOT_INSTALLED" and
            any(v["key"]==THEATER for v in scoped["required_interiors"]) and
            {"trainer_type":"BLUE_JOHTO_DANCE_ROCKET","name":"Rocket","versions":[0]}==
            next(v for v in scoped["trainer_requirements"] if v["trainer_type"]=="BLUE_JOHTO_DANCE_ROCKET"),
            "internal theater progression not an exact model")
    # The preview's older offline/main packaging runtime mount lists are both real
    # allowlists, not an inference from the presence of a source file in Git.
    legacy=["scripts/regions/johto_main_preview.py","scripts/regions/package_johto_offline12.py"]
    mounts=[ast.literal_eval(assign(p,"RUNTIME")) for p in legacy]
    require(mounts==[("JohtoPilot.rb","JohtoRouteTrainers.rb","JohtoViolet.rb","JohtoMainCompile.rb"),
                     ("JohtoPilot.rb","JohtoRouteTrainers.rb","JohtoViolet.rb")],
            "legacy plugin mount lists changed")
    shapes=assign(PKG,"SHAPES")
    require(isinstance(shapes,ast.Dict),"prologue package shape changed")
    jshape=next(v for k,v in zip(shapes.keys,shapes.values,strict=True)
                if ast.literal_eval(k)=="JOHTO")
    require(ast.literal_eval(jshape.elts[0].args[0])=={1002,1074},"prologue IDs changed")
    extra=ast.literal_eval(assign(PKG,"JOHTO_EXTRA").args[0])
    ruby=[p for p in extra if p.endswith(".rb")]
    require(ruby==["Data/blue-mapid-johto-elm-prologue.rb"] and
            "PBS/map_metadata_johto_elm_prologue.txt" in extra,"unexpected staged Johto Ruby or metadata")
    recipe_text=[(ROOT/p).read_text() for p in PATHS]
    require("compile_elm_start" in recipe_text[0] and "PluginManager.runPlugins" in recipe_text[1] and
            "preview.prepare_preview" in recipe_text[2] and "opening.prepare" in recipe_text[2] and
            "prepare_elm_payload" in recipe_text[3] and all(
            all(needle not in t.casefold() for needle in NEEDLES) for t in recipe_text),
            "exact MapID staging/compiler chain changed or now mentions the Theater")
    return {"mapid_johto_prologue_payload_maps":[1002,1074],
            "mapid_johto_prologue_ruby_allowlist":ruby,
            "legacy_boot_runtime_lists":[list(m) for m in mounts],
            "planned_rocket_profile_key":"BLUE_JOHTO_DANCE_ROCKET/Rocket/0",
            "patched_handler_blob":NEW,"source_shared_old_blob":OLD}


def stage_events(path):
    stages=json.loads((path/"johto-stage.json").read_text())
    rows=stages["maps"]
    require(not any(THEATER in str(r) for r in rows),"now stages a real theater, inspect separately")
    ec=[r for r in rows if r["source_id"]==84 and r["symbol"]=="JOHTO_ECRUTEAK_CITY"]
    require(len(ec)==1,"missing exact Ecruteak geometry row")
    mid=ec[0]["destination_id"]
    staged=(path/"Data"/f"Map{mid:03d}.rxdata").read_bytes()
    em=loads(staged).attrs
    info=loads((path/"Data/MapInfos.rxdata").read_bytes())
    require(text(info[mid].attrs["@name"])=="[Johto preview] Ecruteak City" and not em["@events"],
            "Ecruteak terrain now has events or changed identity")
    paths={p.relative_to(path).as_posix() for p in path.rglob("*") if p.is_file()}
    require(not any(p.startswith("Plugins/") or p.endswith((".rb","PluginScripts.rxdata")) or
                    any(n in p.casefold() for n in NEEDLES) for p in paths),
            "unexpected compiled or source plugin in the geometry/opening stage")
    # Evidence is from exact staged Ruby Marshal maps, not a textual grep of
    # the archive. No map interpreter, battle entry point or compiler is run.
    inspected=[loads((path/"Data"/f"Map{r['destination_id']:03d}.rxdata").read_bytes()) for r in rows]
    events=[e for m in inspected for e in m.attrs["@events"].values()]
    assert all(all(cmd.attrs["@code"] in {0,201} for cmd in page.attrs["@list"])
               for e in events for page in e.attrs["@pages"]), "non-transfer story event unexpectedly staged"
    return {"ecruteak_disposable_map_id":mid,"ecruteak_stage_sha256":sha256(staged).hexdigest(),
            "ecruteak_events":len(em["@events"]),"maps":len(rows),"authored_touch_events":len(events),
            "theater_interior":False,"theater_npc_bound":False,"rocket_trainer_compiled":False,
            "hm_grant_compiled":False,"ecruteak_plugin_mounted":False}


def run(root,main_src,patched_src):
    require(root.parent==Path(__import__("os").environ["RUNNER_TEMP"]).resolve() and
            root.name.startswith("jv24-"),"isolated runner scratch only")
    controls=plan_mount_boundary(main_src,patched_src)
    game=root/"game"
    require(not any((game/x).exists() for x in ("Game.exe","saves","Plugins","Data/PluginScripts.rxdata","Data/Scripts.rxdata")),
            "the scoped source must not include a game runtime")
    base_hash=preview.ensure_base(game)
    work=root/".blue-work"
    work.mkdir()
    exe=Path(shutil.which("7z")).resolve(strict=True)
    extract=lambda archive,members:geometry.sevenzip_reader(exe,archive,members)
    acquired=geometry.prepare(work,read=extract)
    src=(acquired/"Data/Map084.rxdata").read_bytes()
    require(sha256(src).hexdigest()=="ba4afcd66478dc0548b323950bdb50aad340fe42db64cecc73fdf8d9b4310346" and
            loads(src).attrs["@events"]=={},"pinned author Ecruteak no longer terrain-only")
    catalog=json.loads((ROOT/"qa/mapid_lab/johto_lab_candidate.json").read_text())["maps"]
    require([r["id"] for r in catalog if r["source_id"]==84 and r["title"]=="Ecruteak City"]==[1006] and
            not any("theater" in r["title"].casefold() or "kimono" in r["title"].casefold() for r in catalog),
            "present MapID candidate already has the Theater or Ecruteak ownership moved")
    a=stage_events(preview.prepare_preview(root,compact_paths=True))
    opened,receipt=opening.prepare(root,read=extract,compact_paths=True)
    b=stage_events(opened)
    require((a["maps"],a["authored_touch_events"],b["maps"],b["authored_touch_events"])==(74,0,77,8) and
            receipt["can_install"] is False and receipt["tested_in_game"] is False and
            a["ecruteak_stage_sha256"]==b["ecruteak_stage_sha256"] and
            preview.ensure_base(game)==base_hash, "opening actual footprint changed")
    print(json.dumps({"marker":"JOHTO_JV24_EXACT_STAGE_APPLICABILITY_BLOCKED_AT_MOUNT",
        "core_source":CORE,"main_source":MAIN,"detached_patch":PATCH,"ecruteak_author_map":84,
        "ecruteak_mapid_lab_reference":1006,"geometry_stage":a,"opening_stage":b,
        "boundary":controls,"installer_activated":False,"runtime_booted":False,"saves_touched":False},sort_keys=True))


if __name__=="__main__":
    run(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
