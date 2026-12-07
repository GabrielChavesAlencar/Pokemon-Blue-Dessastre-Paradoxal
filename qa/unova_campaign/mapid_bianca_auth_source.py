"""Owned Linux source-only integration of the exact Unova 992 candidate."""
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys


REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
REF = "refs/heads/qa/mapid-unova-bw1-source-join"
SOURCE_REV = "4e2989e943691ebb6737a2853e9263b98d2ec4dc"
EXPECTED_LEDGER = "ed694ccdb277452c042b06e7a0414ed19acd81d5944490809d00bc200e48cdad"
DECADES_9077 = "4b77e80d5fcb8842e108952949701f9c080205be3e477d8aaa10c19cd8d6270c"


def check(test, why):
    if not test:
        raise ValueError(why)


def digest(raw):
    return sha256(raw).hexdigest()


def normal(p, parent):
    check(not p.is_symlink() and p.resolve(strict=True).is_relative_to(parent) and p.is_file(),
          f"unexpected or redirected source file: {p.name}")
    return p.read_bytes()


def write_unique(root, rel, blob, *, replacing=None):
    dest = root/rel
    check(dest.resolve().is_relative_to(root) and not dest.is_symlink(), f"unsafe output: {rel}")
    dest.parent.mkdir(parents=True,exist_ok=True)
    if replacing is None:
        with dest.open("xb") as f:
            f.write(blob)
    else:
        check(normal(dest,root)==replacing, f"stale verified target: {rel}")
        sibling = dest.with_name(dest.name+".unova-source-only-tmp")
        with sibling.open("xb") as f:
            f.write(blob)
        sibling.replace(dest)


def read_index_files(root):
    paths={}
    for p in (root/"Data").glob("Map*.rxdata"):
        m=re.fullmatch(r"Map([0-9]+)\.rxdata",p.name)
        if m:
            mid=int(m[1])
            check(p.name==f"Map{mid:03d}.rxdata" and mid not in paths and p.is_file() and
                  not p.is_symlink() and p.resolve(strict=True).is_relative_to(root), "ambiguous archive path")
            paths[mid]=p
    return paths


def authenticate(root,tmp,mounted,archive,spec):
    workspace=Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True)
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    check(sys.platform=="linux" and os.environ.get("GITHUB_ACTIONS")=="true" and
          os.environ.get("GITHUB_REPOSITORY")==REPO and os.environ.get("GITHUB_REF")==REF and
          root==workspace/"authenticated-baseline" and root==Path.cwd().resolve() and
          tmp.parent==runner and tmp.name.startswith("android-kanto-stage-") and
          mounted==root/".blue-work/kanto-mapid-reindexed-182" and mounted.resolve(strict=True)==mounted and
          archive.resolve(strict=True)==archive and archive.is_file() and archive.is_relative_to(tmp) and
          spec["map_count"]==990 and spec["game_exe_started"] is False and spec["active_events_installed"] is False,
          "Unova 992 proof only runs in its isolated disposable source workflow")
    head=subprocess.check_output(["git","--no-replace-objects","-C",str(root),"rev-parse","HEAD"],
                                 text=True,timeout=30).strip()
    check(head==SOURCE_REV,"wrong verified recipe checkout")


def assemble(root,tmp,mounted,archive,seven,spec,source_990):
    authenticate(root,tmp,mounted,archive,spec)
    # Shared verified source builder; the Android branch wrapper and its checks stay unmodified.
    from physical_prologue_baseline import collect_detached_proposals
    from scripts.mapid_windows.physical_prologue_package import SHAPES
    from scripts.mapid_windows.regional_start_stage import prepare as stage_title, PLUGIN
    from physical_prologue_native_stage import append_verified_provider, get_verified_asset, ELM_META
    from server.ruby_marshal import loads

    overrides,joined,elm,birch,sinnoh=collect_detached_proposals(mounted,archive,tmp,seven,spec)
    idx=loads(overrides["Data/MapInfos.rxdata"])
    ec=joined["event_inventory"]
    check(len(idx)==991 and idx.keys()==source_990.keys()|{1074} and
          elm["proposed_mapid"]==1074 and sinnoh["provider_enabled"] is False and
          ec[1074]==5 and ec[2004]==6 and sum(ec[n] for n in SHAPES["SINNOH"][0])==16 and
          not joined["game_exe_started"] and not joined["installer_created"], "wrong authenticated 991 source join")
    check(not (mounted/"Data/Map1074.rxdata").exists(), "Elm mounted before verified override was applied")
    if not (mounted/"Data/blue-compile-request.txt").exists():
        write_unique(mounted,"Data/blue-compile-request.txt",b"compile")
    compile_request=normal(mounted/"Data/blue-compile-request.txt",mounted)
    check(compile_request.strip()==b"compile", "starter compile blockade not intact")

    for rel,raw in overrides.items():
        target="Data/blue-mapid-elm-metadata.txt" if rel==ELM_META else rel
        old_path=mounted/target
        before=normal(old_path,mounted) if old_path.exists() else None
        write_unique(mounted,target,raw,replacing=before)
    get_verified_asset(mounted,birch)
    stage_title(mounted)
    append_verified_provider(mounted,joined,tuple(sorted(idx)),installed=True)

    # Unova-only delta begins after generating exactly the old, genuine source-provider files.
    from mapid_bianca_source_join import BUNDLE, HOUSE, INDEX, OPENING, PALETTE_PATH, ROUTE2, TILESETS, TOWN, prepare
    from mapid_bianca_profile import MODULE, TRAVEL_CALL, event_inventory, rebind_provider, reserve_bianca
    from un02_bianca_mount import static_transfer_targets
    from unova_opening_stage import other_claims
    from qa.mapid_lab import registry

    pre_idx=normal(mounted/INDEX,mounted)
    pre_tiles=normal(mounted/TILESETS,mounted)
    old_index=loads(pre_idx)
    old_paths=read_index_files(mounted)
    check(old_index==idx and old_paths.keys()==old_index.keys() and {1074,9077}<=old_paths.keys(),
          "generated 991 physical index does not match authenticated source")
    claims=other_claims(root/"game")|other_claims(mounted)|{ROUTE2}
    archive_digests={}
    doors={}
    for mid,path in old_paths.items():
        raw=normal(path,mounted)
        archive_digests[mid]=digest(raw)
        world=loads(raw)
        targets,_=static_transfer_targets(
            page for e in world.attrs["@events"].values() for page in e.attrs["@pages"])
        claims|=targets
        if mid in OPENING:
            doors[mid]=event_inventory(world)
    check(archive_digests[9077]==DECADES_9077 and sum(map(len,doors.values()))==12,
          "existing Decades or Unova source evidence differs")
    check(archive_digests[1074]==digest(overrides["Data/Map1074.rxdata"]), "authentic Elm bytes differ")
    frlg=root/".blue-work/frlg-source/Essentials FRLG"
    names=[p.relative_to(mounted).as_posix() for p in old_paths.values()]+[INDEX,TILESETS]
    names += [p.relative_to(mounted).as_posix() for p in (mounted/"Graphics/Tilesets").glob("*")]
    delta,report=prepare(pre_idx,pre_tiles,normal(old_paths[4002],mounted),files=names,claims=claims,
                         read_frlg=lambda rel:normal(frlg/rel,frlg))
    check(set(delta)==BUNDLE and report["unchanged_non_unova"]==984 and report["new_scripts"]==0,
          "unexpected Unova delta extent")
    after=loads(delta[INDEX])
    check(len(after)==992 and after.keys()==old_index.keys()|{HOUSE} and
          all(after[n]==r for n,r in old_index.items()) and ROUTE2 not in after, "index edit exceeded Unova")
    startrel=str(PLUGIN/"RegionStart.rb")
    travelrel=str(PLUGIN/"RegionTravel.rb")
    titlerel=str(PLUGIN/"TitleKanto.rb")
    old_start=normal(mounted/startrel,mounted)
    old_travel=normal(mounted/travelrel,mounted)
    title=normal(mounted/titlerel,mounted)
    check(old_start.count(b"BlueMapIDLabRegionalStart.enable!")==1
          and b'"Data/blue-compile-request.txt"' in old_start
          and old_travel.count(TRAVEL_CALL)==5 and old_start.count(MODULE)==1,
          "genuine title/provider shape differs")
    new_start,policy=rebind_provider(old_start,old_travel,old_index,after)
    check(policy["keys_sha256"]==EXPECTED_LEDGER,"exact world checksum unexpected")

    asset=report["asset"]
    png=normal(frlg/asset["source_member"],frlg)
    check(digest(png)==asset["sha256"] and PALETTE_PATH==asset["target"] and not asset["bundled"],
          "original source-only FRLG palette not verified")
    old_raw={INDEX:pre_idx,TILESETS:pre_tiles,TOWN:normal(old_paths[4002],mounted)}
    for rel,raw in delta.items():
        write_unique(mounted,rel,raw,replacing=old_raw.get(rel))
    write_unique(mounted,PALETTE_PATH,png)
    write_unique(mounted,startrel,new_start,replacing=old_start)
    paths=read_index_files(mounted)
    check(paths.keys()==after.keys() and loads(normal(mounted/INDEX,mounted))==after and
          all(digest(normal(paths[n],mounted))==d for n,d in archive_digests.items() if n!=4002),
          "a previous physical archive changed outside Nuvema")
    for n,original in doors.items():
        result=event_inventory(loads(normal(paths[n],mounted)))
        check(result==original if n!=4002 else len(result)==len(original)+1 and set(original)<set(result),
              "old Unova door changed")
    check(len(event_inventory(loads(normal(paths[HOUSE],mounted))))==1,
          "expected a single plain return event in the new house")
    check(normal(mounted/travelrel,mounted)==old_travel and normal(mounted/titlerel,mounted)==title and
          normal(mounted/"Data/blue-compile-request.txt",mounted)==compile_request and
          not (mounted/"Data/blue-mapid-setup-compiled.txt").exists(), "title/travel/precompile boundaries changed")
    catalog=registry.parse(normal(root/"qa/mapid_lab/extended_registry.json",root))
    proposed=reserve_bianca(catalog)
    reservation=proposed["maps"]["unova:bw:bianca_house"]
    with (tmp/"unova-992-registry-reservation.json").open("x",encoding="utf-8") as f:
        json.dump(reservation,f,sort_keys=True)

    for rel in (startrel,travelrel,titlerel):
        subprocess.run(["ruby","-c",str(mounted/rel)],check=True,timeout=30)
    # Only the exact provider block from the actual mounted file, never engine or the full plug-in.
    mounted_start=normal(mounted/startrel,mounted)
    fragment=mounted_start[mounted_start.index(MODULE):].split(b"\nend\nunless",1)[0]+b"\nend\n"
    payload=json.dumps({"old":sorted(old_index),"new":sorted(after),"module":fragment.decode("utf-8")})
    probe = """d = JSON.parse(STDIN.read)
eval(d.fetch("module"), TOPLEVEL_BINDING, "mounted source provider only")
old = d.fetch("old").to_h { |id| [id,true] }
current = d.fetch("new").to_h { |id| [id,true] }
bad = current.reject { |k,_| k==9077 }.merge(8999=>true)
raise "exact binding" unless BlueMapIDRegionalPrologue.exact_world?(current)
raise "stale or foreign world" unless [old,bad].none? { |idx| BlueMapIDRegionalPrologue.exact_world?(idx) }
"""
    subprocess.run(["ruby","-rjson","-e",probe],input=payload,text=True,check=True,timeout=30)
    return {
        "baseline_maps":991,"candidate_maps":992,"profile_applied_to_actual_source":True,
        "actual_index_sha256":digest(normal(mounted/INDEX,mounted)),"exact_keys_sha256":policy["keys_sha256"],
        "old_provider_sha256":digest(old_start),"new_provider_sha256":digest(mounted_start),
        "unchanged_travel_sha256":digest(old_travel),"unchanged_travel_sites":5,
        "old_index_entries_preserved":991,"old_files_byte_identical":990,"non_unova_byte_identical":984,
        "elm1074_sha256":archive_digests[1074],"decades9077_sha256":archive_digests[9077],
        "preserved_unova_doors":12,"new_unova_doors":2,"route4047_mounted":False,"story_enabled":False,
        "reservation":reservation,"compiler_requested_not_run":True,
        "compiler_legacy_991_checks_unchanged":True,"native":False,"artifact":False,"published":False,
    }
