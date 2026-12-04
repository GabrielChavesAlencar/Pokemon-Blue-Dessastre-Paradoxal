"""Parked: disposable runner-only Hau actor, battle and caps proof."""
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
from alola_hau_seed import COMMIT, ROLES, config, git_blob, seed_spec
from kanto_reindexed_build import stage_verified
from alola_iki_stage import ROOT, need
from alola_opening_topology import routes, verify as verify_topology
from alola_route01_stage import assemble
from server.ruby_marshal import loads
from scripts.official_rules.prepare_restore import Marshal, RubyString, dump

MARKER = "MAPID_ALOLA_AP06F_SCRATCH_CAMPAIGN_FIXED_HAU_AND_CONTROL_OK"
BRANCH = "refs/heads/qa/mapid-pilot-alola-hau-campaign-native"
PROBE = "alola_hau_campaign_native_probe.rb"


def inject(raw):
    stream = Marshal(raw)
    rows = stream.read()
    mains = [row for row in rows if row[1] == b"Main"]
    need(len(mains) == 1 and stream.i == len(raw), "unexpected Game.exe Main archive")
    script = zlib.decompress(mains[0][2]).decode("utf8")
    hook = "    Game.set_up_system"
    need(script.count(hook) == 1 and "AlolaHauCampaignNative" not in script, "unexpected proof hook")
    test = '''    begin
      load "Data/alola_hau_native_witness.rb"
      load "Data/alola_hau_scaler_exemption.rb"
      load "Data/alola_hau_campaign_native_probe.rb"
      AlolaHauCampaignNative.run
    rescue Exception => error
      File.binwrite("Data/blue-alola-hau-campaign-error.txt", error.full_message)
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


def preview_scalers_in_copy(game):
    plugin=(game/"Plugins/ZZZZ Blue Story and Presentation").resolve(strict=True)
    need(plugin.is_relative_to(game) and not plugin.is_symlink(),"source-copy plugin outside scratch")
    probe=ROOT/"qa/mapid_lab/alola_hau_scaler_source_probe.rb"
    patched={}
    for layer,file in (("campaign","Campaign.rb"),("story","Story.rb")):
        upstream=(ROOT/"scripts/battle_polish"/file).read_bytes().replace(b"\r\n",b"\n")
        local=plugin/file
        need(local.is_file() and not local.is_symlink() and local.resolve().is_relative_to(plugin)
             and local.read_bytes().replace(b"\r\n",b"\n")==upstream,
             f"unexpected installed scratch source for {file}")
        expr=f'STDOUT.binmode; STDOUT.write AlolaHauScalerSourceProbe.preview(:{layer},STDIN.binmode.read)'
        staged=subprocess.run(["ruby","-r",str(probe),"-e",expr],input=upstream,capture_output=True)
        need(staged.returncode==0 and len(staged.stdout)>len(upstream),
             f"AP06e source copy failed: {staged.stderr.decode('utf8','replace')[-1800:]}")
        patched[local]=staged.stdout
    # No file outside the freshly staged game is written.
    for local,raw in patched.items():
        local.write_bytes(raw)
    return {p:file_sha(p) for p in patched}


def run(game, kanto_receipt, mesa, receipt):
    runner = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    game = game.resolve(strict=True)
    receipt = receipt.resolve()
    need(os.name == "nt" and os.getenv("GITHUB_ACTIONS") == "true" and
         os.getenv("GITHUB_REF") == BRANCH and
         game == (ROOT / ".blue-work/kanto-mapid-reindexed-178").resolve() and
         receipt.parent == runner and not receipt.exists(), "native pilot is runner/branch-only")
    proven = json.loads(kanto_receipt.read_text(encoding="utf8"))
    need(proven["marker"] == KANTO_MARKER and proven["installed_in_sandbox"] == 178,
         "missing verified Kanto predecessor")
    diagrams, donor = routes()
    topology = json.loads((ROOT/"qa/mapid_lab/alola_opening_topology.json").read_text(encoding="utf8"))
    need(verify_topology(topology, diagrams) == 6, "AP05 predecessor topology is not sealed")
    doc, layers, blocked = diagrams[6010]
    data = game / "Data"
    uncompiled_files = snapshots(data)
    index_file = data / "MapInfos.rxdata"
    palette_file = data / "Tilesets.rxdata"
    uncompiled_index = loads(index_file.read_bytes())
    need(len(uncompiled_files) == len(uncompiled_index) == 385 and 276 in uncompiled_index
         and 278 in uncompiled_index and "map276.rxdata" in uncompiled_files and
         "map6010.rxdata" not in uncompiled_files,"Kanto predecessor is not the expected 385-map set")
    baseline,proof,error = (data/f"blue-alola-hau-campaign-{role}.txt" for role in ("baseline","pass","error"))
    helpers=("alola_hau_native_witness.rb","alola_hau_scaler_exemption.rb")
    for p in (data/"Map6010.rxdata",data/PROBE,*(data/a for a in helpers),baseline,proof,error):
        need(not os.path.lexists(p), "overlay or proof output already present")
    for script in (PROBE,*helpers):
        shutil.copy2(Path(__file__).with_name(script),data/script)
    patched_hashes=preview_scalers_in_copy(game)
    scripts = data/"Scripts.rxdata"
    scripts.write_bytes(inject(scripts.read_bytes()))
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        renderer = mesa/"x64"/f
        if renderer.is_file():
            shutil.copy2(renderer,game/f)
    need((game/"opengl32.dll").is_file(),"missing software renderer")
    profile = runner/"blue-alola-hau-campaign-profile"
    profile.mkdir()
    for folder in ("appdata","local","home","saves"):
        (profile/folder).mkdir()
    nonce = secrets.token_hex(12)
    common = {k:v for k,v in os.environ.items() if not any(c in k.upper() for c in ("TOKEN","SECRET"))}
    common.update(APPDATA=str(profile/"appdata"),LOCALAPPDATA=str(profile/"local"),
                  USERPROFILE=str(profile/"home"),BLUE_ALOLA_HAU_CAMPAIGN_PROFILE=str(profile),
                  BLUE_ALOLA_HAU_CAMPAIGN_NONCE=nonce,GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")

    def boot(phase, claim, expected, attempts):
        env=dict(common,BLUE_ALOLA_HAU_CAMPAIGN_PHASE=phase)
        need(not claim.exists() and not error.exists(),"stale claim or error")
        for i in range(1,attempts+1):
            logfile=profile/f"{phase}-{i}.txt"
            with logfile.open("xb") as log:
                proc=subprocess.Popen([str(game/"Game.exe")],cwd=game,stdin=subprocess.DEVNULL,
                                    stdout=log,stderr=subprocess.STDOUT,env=env)
                try:
                    status=proc.wait(timeout=330 if phase=='hau' else 160)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    status="timeout"
            if error.exists():
                raise RuntimeError(error.read_text(encoding="utf8",errors="replace")[-9000:])
            tail=logfile.read_text(encoding="utf8",errors="replace")[-7000:]
            need(status==0,f"Game.exe {phase} failed ({status}):\n{tail}")
            if claim.exists():
                raw=claim.read_text(encoding="ascii")
                need(raw==expected if isinstance(expected,str) else expected(raw),
                     f"wrong {phase} native receipt")
                return i
            if i==attempts:
                raise RuntimeError(f"missing native {phase} proof:\n"+tail)

    base_marker="MAPID_ALOLA_AP06F_SCRATCH_KANTO_BASELINE_OK"
    baseline_runs=boot("baseline",baseline,f"{nonce},{base_marker}",2)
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
    baseline_compiler_changes=sum(h!=uncompiled_files[p] for p,h in stock.items())
    print(f"{base_marker} archived_map_count={len(stock)} baseline_compiler_changes={baseline_compiler_changes}",flush=True)
    # Windows may rewrite line endings at checkout; the compiler may rewrite PBS.
    # Compare the original bytes from the checked-out Git object, and separately
    # require the one exact Hau section in the compiled profile.
    source_checkout=ROOT/"game"
    need(subprocess.check_output(["git","-C",str(source_checkout),"rev-parse","HEAD"]).decode("ascii").strip()==COMMIT,
         "stock type source Git revision changed")
    type_path,digest,size=ROLES["types"]
    canonical=subprocess.check_output(["git","-C",str(source_checkout),"show",f"HEAD:{type_path}"])
    need(len(canonical)==size and git_blob(canonical)==digest,"Hau type source Git blob not pinned")
    installed=(game/type_path).read_bytes()
    txt=installed.decode("utf-8-sig")
    hdr=re.compile(r"^\[([^\]]+)\][ \t]*$",re.M)
    sections=list(hdr.finditer(txt.replace("\r\n","\n")))
    matched=[i for i,m in enumerate(sections) if m.group(1)=="ALOLAN_USUM_HAU"]
    need(len(matched)==1,"installed trainer type key missing or duplicated")
    j=matched[0]
    normalized=txt.replace("\r\n","\n")
    body=normalized[sections[j].end():sections[j+1].start() if j+1<len(sections) else None]
    rows=[x.strip() for x in body.splitlines() if x.strip() and not x.lstrip().startswith("#")]
    parsed=[tuple(v.strip() for v in x.split("=",1)) for x in rows]
    need(len(parsed)==3 and all(len(v)==2 for v in parsed) and dict(parsed)==
         {"Name":"Alolan Pokemon Trainer","Gender":"Male","SkillLevel":"100"},
         "installed Hau trainer type differs from the pinned record")
    print(f"MAPID_ALOLA_AP06F_HAU_TYPE_PIN_AND_INSTALLED_ROW_OK source_bytes={len(canonical)} installed_bytes={len(installed)}",flush=True)
    assets={path:(game/path).read_bytes() for role,(path,_,_) in ROLES.items() if role!="types"}
    assets[type_path]=canonical
    seeded=seed_spec(config(),assets,"ROWLET")
    need(seeded["materialize"] is False and seeded["actor"]==(8,5) and seeded["event_commands"]==(),
         "detached seed contract unexpectedly asks to materialize")
    overlay=runner/"blue-alola-hau-campaign-overlay"
    staged=assemble(game,overlay,doc,donor,layers,blocked)
    shutil.copy2(overlay/"Data/Map6010.rxdata",data/"Map6010.rxdata")
    shutil.copy2(overlay/"Data/MapInfos.rxdata",data/"MapInfos.rxdata")
    print("MAPID_ALOLA_AP06F_SCRATCH_ROUTE01_OVERLAY_STAGED",flush=True)
    def check_hau_receipt(raw):
        cols=raw.split(",")
        return (cols[:2]==[nonce,MARKER] and len(cols)==8 and
                all(re.fullmatch(r"-?[0-9]+",c) for c in cols[2:]) and
                all(1<=int(cols[i])<=24 for i in (2,5)) and
                all(abs(int(cols[i]))<=5000 for i in (3,6)) and
                all(1<=int(cols[i])<=100 and int(cols[i])!=5 for i in (4,7)))
    route_runs=boot("hau",proof,check_hau_receipt,1)
    need(all(file_sha(path)==digest for path,digest in patched_hashes.items()),
         "temporary AP06e source copies changed during native playback")
    need(compiler_ready(),"compile/profile not clean after Route 1 native proof")
    after=snapshots(data)
    expected_mapset={**stock,"map6010.rxdata":staged["map_sha256"]}
    changed=sorted(k for k in set(after)|set(expected_mapset) if after.get(k)!=expected_mapset.get(k))
    palette_changed=file_sha(palette_file)!=palette_sha
    need(not changed and not palette_changed,
         f"compiled baseline map changed: {changed[:12]}, shared tileset changed={palette_changed}")
    new=loads(index_file.read_bytes())
    need(set(new)==set(old)|{6010} and all(new[mid]==obj for mid,obj in old.items()),
         "Route 1 did not preserve the compiled source index exactly")
    win_moves,win_money,win_control,loss_moves,loss_money,loss_control=map(
        int,proof.read_text(encoding="ascii").split(",")[2:])
    staged.update(marker=MARKER,native_playtest=True,scratch_only=True,observed_decisions=[1,2],
                  commands_for_win=win_moves,commands_for_loss=loss_moves,
                  starter_fixture="ROWLET",actor_runtime_slot=2,route_links_enabled=0,
                  native_story_mode_unchanged=True,patched_plugins_scratch_only=True,
                  audited_native_money_changes=[win_money,loss_money],
                  unowned_control_levels=[win_control,loss_control],
                  baseline_game_processes=baseline_runs,hau_game_processes=route_runs,
                  baseline_compiler_changes=baseline_compiler_changes,prior_map_files_byte_identical=len(stock),
                  prior_index_entries_preserved=len(old),tileset_byte_identical=True)
    receipt.write_text(json.dumps(staged, indent=2)+"\n", encoding="utf8")
    print(MARKER)

def prepare_kanto(receipt):
    # The parked workflow will not call this until its separately named branch exists.
    work=(ROOT/".blue-work").resolve(strict=True)
    base=(ROOT/"game").resolve(strict=True)
    source=(work/"frlg-source/Essentials FRLG").resolve(strict=True)
    out=work/"kanto-mapid-reindexed-178"
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("GITHUB_REF")==BRANCH and
         work.parent==ROOT and base.parent==ROOT and source.is_relative_to(work) and not os.path.lexists(out)
         and receipt.resolve().parent==runner and not os.path.lexists(receipt),
         "Kanto-only build is confined to the parked hosted runner")
    stage_verified(base,source,out,receipt)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--prepare-kanto":
        prepare_kanto(Path(sys.argv[2]))
    else:
        run(*(Path(x) for x in sys.argv[1:]))
