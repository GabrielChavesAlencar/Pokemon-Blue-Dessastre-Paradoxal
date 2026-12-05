"""Mount exactly one authored map in a disposable runner and verify Game.exe."""
import hashlib
import json
import re
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import zlib

from alola_iki_native import KANTO_MARKER
from kanto_reindexed_build import stage_verified
from alola_iki_stage import ROOT, cells, need, plans, read
from alola_hala_iki_contact_fixture import ACTOR, CLASSES, ID, build, inspect_fixture
from alola_hala_trainer_payload import SOURCE, blob, plan_data, prepared
from alola_trainers_school import audit_palette, map_bytes
from scripts.regions.stage import serialize
from server.ruby_marshal import RubyObject, loads
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

MARKER = "MAPID_ALOLA_AL01AJ_HALA_DISPOSABLE_NATIVE_DUEL_OK"
BRANCH = "refs/heads/qa/mapid-alola-hala-battle-native"
PROBE = "alola_hala_battle_windows.rb"


def inject(raw):
    stream = Marshal(raw)
    rows = stream.read()
    mains = [row for row in rows if row[1] == b"Main"]
    need(len(mains) == 1 and stream.i == len(raw), "unexpected Game.exe Main archive")
    script = zlib.decompress(mains[0][2]).decode("utf8")
    hook = "    Game.set_up_system"
    need(script.count(hook) == 1 and "AlolaHalaBattleNative" not in script, "unexpected proof hook")
    test = '''    begin
      load "Data/alola_hala_battle_windows.rb"
      AlolaHalaBattleNative.run
    rescue Exception => error
      File.binwrite("Data/blue-alola-hala-battle6000-error.txt", error.full_message)
      exit! 1
    end
    exit
'''
    mains[0][2] = RubyString(zlib.compress(script.replace(hook, test+hook).encode("utf8")))
    return b"\x04\x08" + dump(rows)


def file_sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def snapshots(data):
    out={}
    for p in data.iterdir():
        if re.fullmatch(r"Map[0-9]+\.rxdata",p.name,re.IGNORECASE):
            name=p.name.casefold()
            need(not p.is_symlink() and name not in out,"unexpected aliased or duplicate map file")
            out[name]=file_sha(p)
    return out


def run(game, kanto_receipt, mesa, receipt):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    game = game.resolve(strict=True)
    receipt = receipt.resolve()
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
         os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF") == BRANCH and
         game == (ROOT / ".blue-work/kanto-mapid-reindexed-178").resolve() and
         receipt.parent == runner and not receipt.exists(), "native contact pilot is runner/branch-only")
    proven = json.loads(kanto_receipt.read_text(encoding="utf8"))
    need(proven["marker"] == KANTO_MARKER and proven["installed_in_sandbox"] == 178,
         "missing verified Kanto predecessor")
    doc, donor = plans()
    layers, blocked = cells(doc)
    need(donor==276 and doc["id"]==ID and ID==6000,"only established Iki owner")
    data = game / "Data"
    uncompiled_files = snapshots(data)
    index_file = data / "MapInfos.rxdata"
    palette_file = data / "Tilesets.rxdata"
    uncompiled_index = loads(index_file.read_bytes())
    need(len(uncompiled_files) == len(uncompiled_index) == 385 and 276 in uncompiled_index
         and 278 in uncompiled_index and "map276.rxdata" in uncompiled_files and
         not (set(uncompiled_index)&{6000,6001,6010,6028,6029,6030,6031}),"Kanto baseline has prior Alola entries")
    baseline,proof,error = (data/f"blue-alola-hala-battle6000-{role}.txt" for role in ("baseline","pass","error"))
    observation="alola_seam_iki_diagnose.rb"
    for p in (data/"Map6000.rxdata",data/PROBE,data/observation,data/"alola_hau_native_witness.rb",baseline,proof,error):
        need(not os.path.lexists(p), "overlay or proof output already present")
    shutil.copy2(Path(__file__).with_suffix(".rb"), data/PROBE)
    shutil.copy2(Path(__file__).with_name(observation),data/observation)
    shutil.copy2(Path(__file__).with_name("alola_hau_native_witness.rb"),data/"alola_hau_native_witness.rb")
    scripts = data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        renderer = mesa/"x64"/f
        if renderer.is_file():
            shutil.copy2(renderer,game/f)
    need((game/"opengl32.dll").is_file(),"missing software renderer")
    profile = runner/"blue-alola-hala-battle6000-profile"
    profile.mkdir()
    for folder in ("appdata","local","home","saves"):
        (profile/folder).mkdir()
    compiler_root = profile/"trainer-compile"
    (compiler_root/"PBS").mkdir(parents=True)
    (compiler_root/"Data").mkdir()
    request = compiler_root/"PBS/trainers_alola_hala_disposable.txt"
    request_data = prepared(plan_data())
    with request.open("xb") as f:
        f.write(request_data)
    template_sha=hashlib.sha256(request_data).hexdigest()
    portrait=read(game,"Graphics/Trainers/GENTLEMAN.png")
    need(blob(portrait)==SOURCE["Graphics/Trainers/GENTLEMAN.png"],
         "existing Kanto battle front differs, never copy or patch art")
    nonce = secrets.token_hex(12)
    common = {k:v for k,v in os.environ.items() if not any(c in k.upper() for c in ("TOKEN","SECRET"))}
    common.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),
                  USERPROFILE=str(profile/"home"),BLUE_ALOLA_HALA_BATTLE6000_PROFILE=str(profile),
                  BLUE_ALOLA_HALA_BATTLE6000_NONCE=nonce,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")

    def boot(phase, claim, expected, attempts):
        env=dict(common,BLUE_ALOLA_HALA_BATTLE6000_PHASE=phase)
        need(not claim.exists() and not error.exists(),"stale claim or error")
        for i in range(1,attempts+1):
            logfile=profile/f"{phase}-{i}.txt"
            with logfile.open("xb") as log:
                proc=subprocess.Popen([str(game/"Game.exe")],cwd=game,stdin=subprocess.DEVNULL,
                                    stdout=log,stderr=subprocess.STDOUT,env=env)
                try:
                    status=proc.wait(timeout=370 if phase=="route" else 160)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    status="timeout"
            if error.exists():
                raise RuntimeError(error.read_text(encoding="utf8",errors="replace")[-9000:])
            tail=logfile.read_text(encoding="utf8",errors="replace")[-7000:]
            need(status==0,f"Game.exe {phase} failed ({status}):\n{tail}")
            if claim.exists():
                got=claim.read_text(encoding="ascii")
                if callable(expected):
                    expected(got)
                else:
                    need(got==expected,f"wrong {phase} native receipt")
                return i
            if i==attempts:
                raise RuntimeError(f"missing native {phase} proof:\n"+tail)

    base_marker="MAPID_ALOLA_AL01AJ_HALA_KANTO_BASELINE_OK"
    baseline_runs=boot("baseline",baseline,f"{nonce},{base_marker},276,278",2)
    def compiler_ready():
        return ((data/"PluginScripts.rxdata").is_file() and
                not (data/"blue-compile-request.txt").exists() and
                not any((profile/"saves").iterdir()))
    need(compiler_ready(),"compiler/profile not clean after Kanto-only baseline")
    stock=snapshots(data)
    old=loads(index_file.read_bytes())
    palette_sha=file_sha(palette_file)
    need(set(stock)==set(uncompiled_files) and set(old)==set(uncompiled_index),
         "Kanto-only compiler changed baseline map ownership")
    normalized=[p for p,h in stock.items() if h!=uncompiled_files[p]]
    print(f"{base_marker} archived_map_count={len(stock)} baseline_compiler_changes={len(normalized)}",flush=True)
    old_spritesheet = read(game,"Graphics/Characters/"+ACTOR["name"]+".png")
    need(hashlib.sha1(f"blob {len(old_spritesheet)}\0".encode()+old_spritesheet).hexdigest()==ACTOR["git_blob"],
         "existing Kanto character graphic is missing or changed; do not add art")
    src=(ROOT/".blue-work/frlg-source/Essentials FRLG").resolve(strict=True)
    _,raw,info=build(src)
    slot=loads((data/"Map276.rxdata").read_bytes()).attrs["@tileset_id"]
    palette=audit_palette(game,loads(palette_file.read_bytes()),slot,doc,layers,blocked)
    qa_map=loads(raw)
    qa_map.attrs["@tileset_id"]=slot
    clean=loads(map_bytes(doc,layers,slot))
    inspect_fixture(clean,qa_map)
    payload=serialize(qa_map,extra_classes=CLASSES)
    building=hashlib.sha256(payload).hexdigest()
    new_infos=dict(old)
    new_infos[ID]=RubyObject("RPG::MapInfo",{"@name":b"[Alola QA] Iki contact fixture","@parent_id":0,
        "@order":max(o.attrs["@order"] for o in old.values())+1,"@expanded":False,"@scroll_x":0,"@scroll_y":0})
    index_bytes=serialize(new_infos)
    need({k:v for k,v in loads(index_bytes).items() if k!=ID}==old and not (data/"Map6000.rxdata").exists(),
         "unsafe scratch overlay index")
    with (data/"Map6000.rxdata").open("xb") as out:
        out.write(payload)
    index_file.write_bytes(index_bytes)
    print("MAPID_ALOLA_AL01AJ_HALA_CONTACT_FIXTURE_STAGED",flush=True)
    compiled_stock=data/"trainers.dat"
    stock_trainers=file_sha(compiled_stock)
    battle_receipt={}
    def parse_battle_claim(raw):
        p=raw.split(",")
        need(p[:9]==[nonce,MARKER,"6000","24","2","1","3","1","0"] and len(p)==16,
             "native witness shape or nonce changed")
        wins,losses,win_cmd,loss_cmd,z_hits,declines,replays=map(int,p[9:])
        need((wins,losses,z_hits,declines,replays)==(1,1,1,2,2) and
             1<=win_cmd<=24 and 1<=loss_cmd<=24,"unverified Hala outcome or native Z-Move")
        battle_receipt.update(native_win=1,native_loss=2,win_commands=win_cmd,
                              loss_commands=loss_cmd,enemy_alloutpummeling_hits=z_hits,
                              declined_without_battle=declines,repeats_refused=replays)
    route_runs=boot("route",proof,parse_battle_claim,1)
    compiled_output = compiler_root/"Data/trainers.dat"
    need(compiled_output.is_file() and not compiled_output.is_symlink() and compiled_output.stat().st_size > 0 and
         file_sha(compiled_stock)==stock_trainers and request.read_bytes()==request_data and
         list(p.name for p in (compiler_root/"Data").iterdir())==["trainers.dat"],
         "compiler output escaped the disposable root or changed baseline trainer data")
    need(compiler_ready(),"compile/profile not clean after native Hala contact")
    after=snapshots(data)
    expected_mapset={**stock,"map6000.rxdata":building}
    need(after==expected_mapset and file_sha(palette_file)==palette_sha and
         read(game,"Graphics/Characters/"+ACTOR["name"]+".png")==old_spritesheet,
         "scratch game altered a prior map, Kanto palette or stock walking resource")
    updated=loads(index_file.read_bytes())
    need(set(updated)==set(old)|{ID} and all(updated[mid]==obj for mid,obj in old.items()),
         "disposable Iki fixture did not preserve prior index entries exactly")
    receipt.write_text(json.dumps(dict(info,marker=MARKER,verified_native_contact=True,native=True,installed=False,
        fixture_only=True,fallback_label=ACTOR["label"],original_hala=False,native_move_count=24,
        native_blocked_probes=2,observed_actor_count=1,prior_map_files_byte_identical=len(stock),
        prior_index_entries_preserved=len(old),same_iki_return=True,save_files=0,north_open=False,
        south_open=False,battle_started=True,story_bound=False,uploaded_asset=False,
        prior_compiler_changes=len(normalized),baseline_game_processes=baseline_runs,
        route_game_processes=route_runs,native_palette=palette,scratch_map_sha256=building,
        candidate_pbs_sha256=template_sha,temporary_compiled_trainer_sha256=file_sha(compiled_output),
        clean_baseline_trainers_unchanged=True,actual_npc_trainer_constructed=True,
        verified_party_members=3,verified_challenge_items_granted=0,battle_portrait_disclosed="KANTO_GENTLEMAN_BATTLE_FRONT_FALLBACK",
        native_campaign_tested=False,**battle_receipt
        ),indent=2)+"\n",encoding="utf8")
    print(MARKER)


def prepare_kanto(receipt):
    """Reuse the verified builder from this separately guarded pilot branch."""
    work = (ROOT/".blue-work").resolve(strict=True)
    source = (work/"frlg-source/Essentials FRLG").resolve(strict=True)
    out = work/"kanto-mapid-reindexed-178"
    base = (ROOT/"game").resolve(strict=True)
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
         os.getenv("GITHUB_REPOSITORY") == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF") == BRANCH and work.parent == ROOT and base.parent == ROOT and
         source.is_relative_to(work) and not os.path.lexists(out) and
         receipt.resolve().parent == runner and not os.path.lexists(receipt),
         "Kanto build requires a clean pilot runner")
    stage_verified(base, source, out, receipt)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    elif len(sys.argv) == 5 and all(a and not a.startswith("-") for a in sys.argv[1:]):
        run(*(Path(x) for x in sys.argv[1:]))
    else:
        raise SystemExit("expected --prepare-kanto RECEIPT, or GAME KANTO_RECEIPT MESA NATIVE_RECEIPT")
