"""Shared no-credential MapID assembly entry point used by the portable setup.

The optional revision publishes a fully compiled runtime into the owned Lab folder.
"""
from pathlib import Path
from hashlib import sha256
import os
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.mapid_windows.acquire_inputs import acquire_inputs, need
from scripts.mapid_windows.deployment import all_parents
from scripts.mapid_windows.stage_checkout import stage_recipe


def hosted_renderer(scratch, seven):
    value=os.getenv("BLUE_MAPID_SETUP_HOSTED_MESA")
    if not value:
        return None
    need(os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("GITHUB_REF") in ("refs/heads/feature/mapid-windows-integrado", "refs/heads/qa/mapid-win183-native", "refs/heads/qa/mapid-hoenn-start-metadata", "refs/heads/qa/mapid-kanto-native-start", "refs/heads/qa/mapid-decades-9000", "refs/heads/qa/mapid-windows-phase2", "refs/heads/qa/mapid-windows-phase3", "refs/heads/qa/mapid-regional-travel-johto", "refs/heads/qa/mapid-regional-travel-hoenn", "refs/heads/qa/mapid-regional-travel-sinnoh", "refs/heads/qa/mapid-regional-travel-unova", "refs/heads/qa/mapid-regional-travel-kalos", "refs/heads/qa/mapid-five-starts-install", "refs/heads/qa/mapid-physical-installer-parity", "refs/heads/qa/mapid-iniciais-hoenn-fixes", "refs/heads/qa/mapid-regional-opening-audio", "refs/heads/qa/mapid-windows-kalos-r04-native-walk"),
         "Software renderer override is only for this hosted Lab workflow.")
    src=all_parents(Path(value)).resolve(strict=True)
    need(src==Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)/"blue-mapid-verified-mesa.7z" and
         src.stat().st_size<600_000_000,"unexpected hosted renderer source")
    digest=sha256()
    with src.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024*1024),b""):
            digest.update(chunk)
    need(digest.hexdigest()=="da0f71d9181b672c1918f3c342f11118c687f6059a46b16502845160733cc388",
         "hosted renderer digest mismatch")
    out=scratch/"verified-ci-mesa"
    out.mkdir()
    members=["x64/"+part for part in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll")]
    subprocess.run([str(seven),"x",str(src),f"-o{out}",*members,"-y","-bd"],check=True,timeout=120)
    return out



def kalos_windows_preimages(scratch, seven, archive, git):
    # Collect only file identity and topology in the hosted source-only entry point.
    import json
    from server.ruby_marshal import loads
    from scripts.mapid_windows.deployment import plain
    from qa.mapid_lab.physical_prologue_baseline import compose_verified_baseline, join_proposals
    ref="refs/heads/qa/mapid-windows-kalos-r04-native-walk"
    head=subprocess.check_output([str(git),"rev-parse","HEAD"],cwd=ROOT,text=True,timeout=10).strip()
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")==ref and
         os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_SHA")==head,"unapproved Windows source preimage run")
    deployment=Path(os.environ["LOCALAPPDATA"])/"BlueMapIDLabDeployment"
    need(not deployment.exists(),"preimage workflow refuses an existing install")
    game, baseline=compose_verified_baseline(scratch)
    overrides, story_regions, _, _, _=join_proposals(game,archive,scratch,seven,baseline,portable=True)
    def raw(rel):
        if rel in overrides:
            return overrides[rel]
        return plain(game/rel).read_bytes()
    def sh(data):
        return sha256(data).hexdigest()
    index=raw("Data/MapInfos.rxdata")
    palettes=raw("Data/Tilesets.rxdata")
    ids,pal=loads(index),loads(palettes)
    need(len(ids)==991 and 1074 in ids,"regional join did not assemble the pinned 991 baseline")
    preflight=json.loads((scratch/"blue-mapid-ib04k-preflight.json").read_text(encoding="utf-8"))
    stage=game/"Data/blue-mapid-ib04k-overlay"
    cfg=plain(stage/"config.dat").read_bytes()
    need(sh(cfg)==preflight["config_sha256"] and preflight["doors"]==20,"legacy opening config changed")
    maps={}
    for mid in (5007,5008,5022,5099,5106,5109,5110,5111,5112):
        rel=f"Data/Map{mid}.rxdata"
        seed=raw(rel)
        owned=preflight["maps"].get(rel)
        if owned:
            need(sh(seed)==owned["original_sha256"],"legacy base preimage changed")
            effective=plain(stage/f"Map{mid}.rxdata").read_bytes()
            need(sh(effective)==owned["projected_sha256"],"legacy opening projection changed")
        else:
            effective=seed
        world=loads(effective)
        slot=world.attrs["@tileset_id"]
        need(mid in ids and 0<slot<len(pal) and pal[slot].attrs["@id"]==slot,
             "incorrect Windows map or palette owner")
        maps[mid]={"base":sh(seed),"after_legacy_mount":sh(effective),"slot":slot,
                   "event_ids":sorted(world.attrs["@events"]),"legacy_overlay":bool(owned)}
    need(maps[5008]["legacy_overlay"] and not maps[5109]["legacy_overlay"],"unexpected opening boundary")
    need(not deployment.exists(),"source-only preimage must not install")
    print("MAPID_WINDOWS_KALOS_EXTENSION_PREIMAGES_OK "+json.dumps({
        "head":head,"maps":maps,"index_count":len(ids),"index_sha256":sh(index),
        "palette_sha256":sh(palettes),"palette_slots":len(pal),"legacy_doors":20,
        "compiled":False,"installed":False,"published":False},sort_keys=True),flush=True)
    from qa.mapid_lab.kalos_windows_r04_r06_candidate_join import stage as stage_kalos_extension
    stage_kalos_extension(scratch,game,ROOT,overrides,head,seven=seven,story_regions=story_regions)
    need(not deployment.exists(),"the joined candidate must not install the game")


def main(scratch, seven, git, revision=None, *, phase2=False):
    area=all_parents(ROOT.parent).resolve(strict=True)
    need(ROOT==area/"project" and area.name.startswith("recipe-"),"Área do executável inesperada.")
    need(scratch==area/"scratch" and seven==area/"x64/7za.exe" and git==area/"git/cmd/git.exe",
         "A montagem só aceita as ferramentas da preparação isolada.")
    if phase2:
        need(os.getenv("GITHUB_ACTIONS") == "true" and
             os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-windows-phase2" and
             os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
             revision == os.environ["GITHUB_SHA"], "unexpected phase 2 workflow")
        head = subprocess.check_output([str(git), "rev-parse", "HEAD"], cwd=ROOT, text=True, timeout=10)
        need(head.strip() == revision, "unexpected phase 2 checkout revision")
    cache = None
    if revision is not None and not phase2:
        from scripts.mapid_windows.deployment import plain, version
        version(revision)
        owner = plain(area.parent / ".blue-mapid-setup-owner")
        need(area.parent.name == "BlueMapIDLabSetupCache" and owner.is_file() and
             owner.read_bytes() == b"blue-mapid-lab-setup-cache-v1", "cache portátil sem titularidade")
        cache = plain(area.parent / "source-archives")
        from scripts.mapid_windows.install_prepared import recover_built
        if recover_built(area.parent.parent / "BlueMapIDLabDeployment", revision):
            return
        from scripts.mapid_windows.johto_verified_bgm import preflight as preflight_johto_audio
        preflight_johto_audio(scratch)
    archive = acquire_inputs(scratch, seven, git, archive_cache=cache)
    stage_recipe(scratch, seven, portable=True, johto_archive=archive)
    if revision is None and not phase2 and os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-windows-kalos-r04-native-walk":
        kalos_windows_preimages(scratch,seven,archive,git)
    if phase2:
        from migration_phase2_build import build
        build(scratch, hosted_renderer(scratch, seven))
    elif revision is not None:
        from scripts.mapid_windows.deployment import version
        from scripts.mapid_windows.physical_prologue_release import prepare
        from scripts.mapid_windows.install_prepared import install_built
        version(revision)
        mesa=hosted_renderer(scratch,seven)
        runtime=prepare(scratch,seven,archive,mesa=mesa)
        install_built(runtime,area.parent.parent/"BlueMapIDLabDeployment",revision)


if __name__=="__main__":
    phase2 = len(sys.argv) == 6 and sys.argv[4] == "--phase2"
    need(len(sys.argv) in (4,5) or phase2,"invalid installer build arguments")
    main(*(Path(p).resolve(strict=True) for p in sys.argv[1:4]),
         revision=sys.argv[-1] if len(sys.argv) > 4 else None, phase2=phase2)
