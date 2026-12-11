"""Hosted Windows compile-only staging for a disposable R04 recipe.

No installation, game play, save mount, artifact upload, or acceptance of an existing profile.
"""
import json
import os
from hashlib import sha256
from pathlib import Path

from server.ruby_marshal import loads
from scripts.mapid_windows.deployment import all_parents, plain, need

BRANCH="refs/heads/qa/mapid-windows-kalos-r05-source"
STAGE="Data/blue-mapid-kalos-r04-native-stage"
NATIVE="Data/blue-mapid-kalos-r04-native-proof.txt"
PLUGIN="Plugins/ZZZZ Blue MapID Kalos R04"
INDEX="abed2b5d5968b21443308daf9e3d00575b5841e294bd9dea0baae5b4479ea15b"


def digest(raw):
    return sha256(raw).hexdigest()


def write(path,data,*,replace=False):
    target=all_parents(path)
    with target.open("wb" if replace and target.is_file() else "xb") as stream:
        stream.write(data)
    need(target.read_bytes()==data,"Native source staging read-back differs: "+path.name)


def probe_r06_seam_from_native_r05(game, recipe, scratch, head):
    """Inspect genuine disposable files post-R05 compile without mounting the R06 probe."""
    from copy import deepcopy
    from scripts.regions.stage import serialize
    from qa.mapid_lab.kalos_windows_r04_r06_candidate_join import portal
    import kalos_opening_bundle as bundle

    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
         os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-windows-kalos-r05-source" and
         (os.getenv("GITHUB_WORKFLOW")=="MapID Windows Kalos - fronteira real R05 para R06" or
          (os.getenv("GITHUB_WORKFLOW")=="MapID Windows Kalos - caminhada R06 descartável" and
           os.getenv("BLUE_MAPID_R06_WALK")=="1")) and
         os.getenv("GITHUB_SHA")==head and
         scratch==recipe.parent/"scratch" and
         game.resolve(strict=True).is_relative_to((recipe/".blue-work").resolve(strict=True)) and
         Path(bundle.__file__).resolve().is_relative_to(recipe/"kalos-provenance"),
         "R06 exact preimage check requires the isolated hosted proof")
    region_files=[f"Data/Map{i}.rxdata" for i in (5022,5071,5099,5106,5109,5110,5111,5112,5139)]
    keys=["Data/MapInfos.rxdata","Data/Tilesets.rxdata",*region_files]
    raw={key:plain(game/key).read_bytes() for key in keys}
    expected={
       "Data/Map5022.rxdata":"388dff5bfc9051edab1268d35e0169d7e2344b7ee67d396aaa25407b0c433163",
       "Data/Map5071.rxdata":"9be5053344ce84b87639a609e5bb28c468109ccba0ad60769144c6d31c60c33b",
       "Data/Map5099.rxdata":"60d50391aa96e697d3b8c6c60473a8861550143ccfff674dc765bb127f60bcd0",
       "Data/Map5110.rxdata":"c24f30598ee9a2cfd401f8f164ddb843eb66d7aa9003bdbbc2ce9673ac112b2d",
       "Data/Tilesets.rxdata":"c307746a66ba7dd2bc8b40f3d007028c940aec08daa806ea3f4a3717c7ec1903",
       "Data/Map5106.rxdata":"72408540f221715e6fac2360877469833ef73a8be4bd0c4c74afaf8f3150f211",
       "Data/Map5111.rxdata":"aaa93f60e59ef7edaa223280e8c4c375f46718dec19443360e036120c64421de",
       "Data/Map5112.rxdata":"000afde66b33720536a1be302efc07c3cffbae346b1599f164086167b2fe15fc",
       "Data/Map5139.rxdata":"eefbc3f6ff4d194694010cf688dc3961fe6f7b919bc5024ae269718ea7e8e45a",
       "Data/Map5109.rxdata":"f6b031340f3635cccfde90207943846547c5e3774081e4b94516fa7f8e94f9f3",
    }
    need(all(digest(raw[k])==v for k,v in expected.items()),"R05 preimage differs from verified native run")
    infos=loads(raw["Data/MapInfos.rxdata"])
    palette=loads(raw["Data/Tilesets.rxdata"])
    need(len(infos)==991 and digest(raw["Data/MapInfos.rxdata"])==INDEX and len(palette)==220,
         "index or palette size changed")
    before=loads(raw["Data/Map5110.rxdata"])
    projected=deepcopy(before)
    eid,event,page,args=portal(projected,5022)
    old=list(args)
    need(eid==1 and [event.attrs["@x"],event.attrs["@y"]]==[0,37] and
         page.attrs["@trigger"]==1 and [cmd.attrs["@code"] for cmd in page.attrs["@list"]]==[201,0] and
         len(args)==6 and args[:4]==[0,5022,31,14] and portal(projected,5099)[0]==2,
         "genuine R05 transfer identity drift")
    args[2:5]=[76,58,4]
    encoded=serialize(projected,bundle.EVENT_CLASSES)
    need(loads(encoded)==projected,"changed R05 failed native data readback")
    args[:]=old
    need(projected==before and all(plain(game/k).read_bytes()==v for k,v in raw.items()),
         "projection changed other R05 data or wrote the game")
    folders = os.getenv("BLUE_MAPID_R06_PACKET_ROOT")
    if folders:
        expected_root = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True) / (
            "kalos-r06-packets-"+os.environ["GITHUB_RUN_ID"])
        packet = Path(folders).resolve(strict=True)
        need(packet == expected_root and not expected_root.is_symlink(), "unowned R06 packet path")
        from qa.mapid_lab.kalos_windows_r06_overlay_packet import stage
        stage(scratch,packet,raw,encoded,bundle)
    print("MAPID_WINDOWS_KALOS_R06_REAL_R05_PREIMAGE_OK "+json.dumps({
      "head":head,"map_count":len(infos),"palette_count":len(palette),"r05_event":eid,
      "source_verified":len(expected),"old_arrival":[31,14],"new_arrival":[76,58],
      "r05_redirect_sha256":digest(encoded),"writes":0,"mounted_r06":False,
      "native_r05_compiled":True,"played":False,"installed":False,"published":False,
    },sort_keys=True),flush=True)


def native(scratch,game,recipe,seven,head,physical,legacy,modified,art,expected_palette,story_proof,*,story_regions):
    from scripts.mapid_windows.assemble_sources import hosted_renderer
    from scripts.mapid_windows.runtime_prepare import finish_prepared
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and os.getenv("GITHUB_REF")==BRANCH and
         os.getenv("GITHUB_SHA")==head and os.getenv("GITHUB_REPOSITORY")==
         "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         scratch==recipe.parent/"scratch" and recipe.parent.name.startswith("recipe-") and
         game.resolve()==recipe/".blue-work/kanto-mapid-reindexed-182" and
         not (Path(os.environ["LOCALAPPDATA"])/"BlueMapIDLabDeployment").exists(),
         "Native Kalos build required a fresh hosted compile-only scope")
    mesa=hosted_renderer(scratch,seven)
    need(mesa and (mesa/"x64/opengl32.dll").is_file(),"Missing verified Windows renderer")
    need(set(modified)=={f"Data/Map{i}.rxdata" for i in (5001,5004,5008,5010,5099,5109)} and
         len(art)==1 and digest(physical["Data/MapInfos.rxdata"])==INDEX and
         digest(expected_palette)=="add6387e4ff8284f66bf8a09633bb4f31d3b67dd91a55588efab003c0583a14c",
         "R04 native bundle differs from the proven source projection")
    for rel,data in physical.items():
        write(game/rel,data,replace=True)
    staging=all_parents(game/STAGE)
    staging.mkdir()
    for rel,data in modified.items():
        write(staging/Path(rel).name,data)
    write(staging/"Tilesets.rxdata",expected_palette)
    for rel,data in art.items():
        write(game/rel,data)
    for label in ("KalosWindowsR04Admission.rb","KalosWindowsNativeCompileOnly.rb"):
        write(staging/label,plain(recipe/"qa/mapid_lab"/label).read_bytes())
    sidecar=all_parents(scratch/"kalos-r04-viola-source")
    plugin=all_parents(game/PLUGIN)
    plugin.mkdir()
    write(plugin/"meta.txt",b"Name = Blue MapID Kalos R04\nVersion = 1.0\nEssentials = 21.1\n")
    for rel,pin in story_proof["pbs"].items():
        raw=all_parents(sidecar/rel).read_bytes()
        need(digest(raw)==pin,"Pinned provider or PBS content changed")
        label=Path(rel).name
        dest=plugin if label.endswith(".rb") else staging
        write(dest/label,raw)
    before={rel:digest(plain(game/rel).read_bytes()) for rel in (
        "Data/Map5022.rxdata","Data/Map5106.rxdata","Data/Map5110.rxdata",
        "Data/Map5111.rxdata","Data/Map5112.rxdata")}
    control=game/"Data/blue-kalos-opening-battle-ready.txt"
    ids=tuple(sorted(loads(physical["Data/MapInfos.rxdata"])))
    from qa.mapid_lab.kalos_windows_native_walk import stage_title,run
    topology=plain(game/"Data/blue-mapid-ib04k-overlay/config.dat").read_bytes()
    stage_title(game,recipe,story_regions,ids)
    rt=finish_prepared(game,scratch,mesa=mesa,physical_ids=ids,kalos_compile=True)
    need(rt==game and all(digest(plain(game/rel).read_bytes())==val for rel,val in before.items()) and
         digest(plain(game/"Data/MapInfos.rxdata").read_bytes())==INDEX and
         all(plain(game/rel).read_bytes()==raw for rel,raw in modified.items()) and
         plain(game/"Data/Tilesets.rxdata").read_bytes()==expected_palette and
         all(plain(game/rel).read_bytes()==raw for rel,raw in legacy.items() if rel not in modified),
         "Native compile mutated an unrelated map or did not apply the exact R04 output")
    proof=plain(game/NATIVE)
    rows=proof.read_text(encoding="ascii").strip().split(",")
    need(len(rows)==8 and rows[1:4]==["991","20","218"] and rows[-2:]==["2","12"] and
         all(x.isdecimal() and int(x)>0 for x in rows[4:6]),
         "The genuine engine did not emit the exact Viola compile proof")
    need(plain(control).read_bytes()==b"BLUE_KALOS_OPENING_BATTLE_V1_READY\n" and
         not (game/"Data/blue-kalos-post-viola-ready.txt").exists(),"Viola and later ready flags differ")
    proof.unlink()
    profile=all_parents(scratch/"blue-mapid-setup-build-profile")
    need(not any(p.is_file() and p.suffix.lower() in (".rxdata",".sav",".save")
                 for p in profile.rglob("*")),"Compile-only boot unexpectedly created a save")
    print("MAPID_WINDOWS_KALOS_R04_VIOLA_NATIVE_COMPILED_OK "+json.dumps({
       "head":head,"map_ids":991,"original_doors":20,"r04_palette":218,
       "before_native_types":int(rows[4]),"before_native_trainers":int(rows[5]),
       "types_added":2,"trainers_added":12,"viola":[["SURSKIT",10],["VIVILLON",12]],
       "compiled_hashes":{rel:digest(plain(game/rel).read_bytes()) for rel in (
          "Data/trainers.dat","Data/trainer_types.dat","Data/PluginScripts.rxdata")},
       "r05_r06_open":False,"native_compile":True,"title_enabled":False,
       "battle_played":False,"installed":False,"published":False}, sort_keys=True),flush=True)
    try:
        from qa.mapid_lab.kalos_windows_r05_source import prepare
        prepare(scratch,game,recipe,head)
        from qa.mapid_lab.kalos_windows_r05_native_compile import compile_only
        compile_only(scratch,game,recipe,mesa,head,keep_ready=True)
        r06=os.getenv("BLUE_MAPID_R06_WALK")=="1"
        if r06 or os.getenv("BLUE_MAPID_R06_PREIMAGE_ONLY")=="1":
            probe_r06_seam_from_native_r05(game,recipe,scratch,head)
            if not r06:
                return
        if r06:
            from qa.mapid_lab.kalos_windows_r06_mount_scope import mounted
            provider=Path(os.environ["RUNNER_TEMP"])/( "kalos-r06-provider-"+os.environ["GITHUB_RUN_ID"]+".rb")
            with mounted(scratch,game,recipe,provider,head):
                short=all_parents(recipe.parent/"run")
                need(not os.path.lexists(short),"Old R06 short native root exists")
                os.rename(game,short)
                try:
                    run(scratch,short,recipe,mesa,head,topology)
                finally:
                    os.rename(short,game)
            print("MAPID_WINDOWS_KALOS_R06_NATIVE_QA_ROLLBACK_OK",flush=True)
            return
        short=all_parents(recipe.parent/"run")
        need(not os.path.lexists(short),"Old short native walk root exists")
        os.rename(game,short)
        try:
            run(scratch,short,recipe,mesa,head,topology)
        finally:
            os.rename(short,game)
    finally:
        control.unlink()
        (game/"Data/blue-kalos-post-viola-ready.txt").unlink(missing_ok=True)
