"""Native dry Action pair. Hosted-only Windows disposable game and zero saves."""
from hashlib import sha1
import importlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys

import galar_g01l_windows_native as prior
from galar_postwick_pilot import ROOT, check, loads, obj, serialize

BRANCH="refs/heads/qa/galar-weald-approved-20261212"
STAGE_COMMIT="4686d29eac036e9afc35cee7e53423dbc0ee6de3"
STAGE_RUN=49015366528
GATE_HOP_BLOB="735dadb838fb63d9758fb7317f32cea975a7eae8"
GATE_OPENING_BLOB="292d94d6d3d14ee57946def270f119c21dcdbee2"
MARKER="MAPID_GALAR_WEALD_V2_NATIVE_DRY_ACTION_PAIR_OK"
ACTIONS=[[7000,7022,48,66],[7022,7000,1,30]]
TARGET=7022

def git_blob(raw):
    return sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()

def mount_weald(game,stage,r):
    data=game/"Data"
    ip,rp=data/"MapInfos.rxdata",data/"Tilesets.rxdata"
    original={p:p.read_bytes() for p in (ip,rp)}
    infos,roles=[loads(original[p]) for p in (ip,rp)]
    source=stage/"Data"/"Map7022.rxdata"
    rr=stage/"Data"/"Tilesets.rxdata"
    name="QA_Galar_Weald_7022_V2"
    atlas=stage/"Graphics"/"Tilesets"/(name+".png")
    check(7000 in infos and TARGET not in infos and
          all(prior.sha(p)==r[k] for p,k in ((source,"map_sha256"),(rr,"roles_sha256"),(atlas,"atlas_sha256"))) and
          all(TARGET not in (row[0],row[3]) for row in loads((data/"map_connections.dat").read_bytes())),
          "Weald mount would replace content or add a cardinal seam")
    m=loads(source.read_bytes()); proto=loads(rr.read_bytes())
    check(m.name=="RPG::Map" and m.attrs["@tileset_id"]==1 and [m.attrs["@width"],m.attrs["@height"]]==[50,72]
          and not m.attrs["@events"] and not m.attrs["@encounter_list"] and len(proto)==2 and proto[0] is None and
          proto[1].name=="RPG::Tileset" and proto[1].attrs["@id"]==1 and proto[1].attrs["@tileset_name"]==name.encode(),
          "invalid detached Weald map/role")
    old_roles=list(roles);old_infos=dict(infos)
    role=proto[1]
    m.attrs["@tileset_id"]=role.attrs["@id"]=len(roles)
    roles.append(role)
    infos[TARGET]=obj("RPG::MapInfo",name=b"Galar QA Slumbering Weald",parent_id=0,
                      order=max(v.attrs["@order"] for v in infos.values())+1,expanded=False,scroll_x=0,scroll_y=0)
    added={data/source.name:serialize(m),game/"Graphics"/"Tilesets"/atlas.name:atlas.read_bytes()}
    check(all(not p.exists() for p in added) and roles[:-1]==old_roles and all(infos[k]==v for k,v in old_infos.items()),
          "native Weald collides with the pinned base")
    check(loads(added[data/source.name]).attrs["@data"].data==m.attrs["@data"].data,"authored native layers changed")
    mapped={ip:serialize(infos),rp:serialize(roles)}
    for p,b in added.items():
        with p.open("xb") as f:f.write(b)
    for p,b in mapped.items():p.write_bytes(b)
    return original,added,mapped

def run(base,art,hop_archive,archive,mesa,previous,receipt):
    prior.BRANCH=BRANCH
    runner=prior.runner_guard(receipt)
    base=base.resolve(strict=True)
    check(base==ROOT/"game" and subprocess.check_output(
        ["git","-C",str(base),"rev-parse","HEAD"],text=True).strip()==prior.BASE_HEAD,"wrong pinned Windows base")
    archive=prior.regular(archive,runner,600_000_000)
    pre=json.loads(prior.regular(previous,runner,10_000).read_bytes())
    check(pre.get("schema")=="galar-weald-approved-v2-detached-wire-v1" and pre.get("dry_cells")==374 and
          pre.get("events")==pre.get("encounters")==0 and pre.get("native_game") is False and
          pre.get("map_sha256")=="195bd9fac5bc8df066175f3e62c8aac2688d051e89758248a77969b5c7dc9261",
          "previous detached source witness mismatched")
    mesa=mesa.resolve(strict=True)
    check(mesa.parent==runner and mesa.name=="blue-galar-l-mesa","unverified Mesa path")
    pair=prior.windows_backend(archive)
    sys.modules["galar_route01_v3_stage"]=pair.prior
    try:
        weald=importlib.import_module("galar_weald_v2_stage")
    finally:
        del sys.modules["galar_route01_v3_stage"]
    pair_stage=runner/"blue-galar-weald-pair"
    forest_stage=runner/"blue-galar-weald-detached"
    pair.stage(art,archive,pair_stage)
    weald.stage(art,archive,forest_stage)
    current=json.loads((forest_stage/"receipt.json").read_bytes())
    check(all(pre[k]==current[k] for k in ("map_sha256","roles_sha256","layer_sha256","archive_commit","contacts")),
          "Windows staging did not rebuild the approved map and topology byte-for-byte")
    pair_wire=json.loads((pair_stage/"wire-receipt.json").read_bytes())
    game=runner/"blue-galar-weald-candidate"
    profile=runner/"blue-galar-l-profile"
    check(not game.exists() and not profile.exists(),"fresh Windows QA space required")
    before=prior.snapshot(base)
    shutil.copytree(base,game,ignore=shutil.ignore_patterns(".git"))
    profile.mkdir()
    for f in ("appdata","local","home","saves"):(profile/f).mkdir()
    prior.no_saves(game,profile)
    # These trusted script sources only expose real read-only completion predicates here.
    hop=(hop_archive/"scripts"/"regions"/"GalarFirstHopBattle.rb").read_bytes()
    opening=(ROOT/"scripts"/"regions"/"GalarApprovedOpening.rb").read_bytes()
    check(git_blob(hop)==GATE_HOP_BLOB and git_blob(opening)==GATE_OPENING_BLOB,
          "authenticated predicate source drift")
    scripts=game/"Data"/"Scripts.rxdata"
    hook=game/"Data"/"galar_g01l_proof.rb"
    old_scripts=scripts.read_bytes()
    check(not hook.exists(),"Game.exe observer collision")
    country=(ROOT/"scripts"/"regions"/"GalarWealdDoor.rb").read_bytes()
    hook.write_bytes(b"\n".join([Path(prior.__file__).with_suffix(".rb").read_bytes(),opening,hop,country,
                                 Path(__file__).with_suffix(".rb").read_bytes()]))
    scripts.write_bytes(prior.inject(old_scripts))
    for f in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        libr=mesa/"x64"/f
        if libr.is_file():shutil.copy2(libr,game/f)
    check((game/"opengl32.dll").is_file(),"renderer not staged")
    token=secrets.token_hex(12)
    cp,n,first=prior.exe(game,profile,"compile","compiled.json",token,2)
    check(first["no_peer_maps"] is True and (game/"Data"/"PluginScripts.rxdata").is_file()
          and not (game/"Data"/"blue-compile-request.txt").exists(),"clean native compile not witnessed")
    clean=prior.snapshot(game)
    pc,pfiles,pex=prior.mount(game,pair_stage,pair_wire)
    try:
        fc,ffiles,fex=mount_weald(game,forest_stage,current)
        try:
            pid,_,r=prior.exe(game,profile,"weald","weald-native.json",token,1)
            check(pid!=cp and r["marker"]==MARKER and r["actions"]==ACTIONS and
                  r["production_denied"]==r["qa_disabled_denied"]==1 and r["story_receipt"] is False and
                  r["qa_readiness_override"] is True and r["encounters"]==r["saves"]==0 and
                  r["cardinal_denials"]==2 and r["native_frames"]>0 and r["walk_moves"]>=82,
                  "invalid native Weald dry receipt")
            prior.no_saves(game,profile)
            expected={**pex,**fex,**ffiles}
            check(all(p.read_bytes()==b for p,b in expected.items()) and
                  all(prior.sha(p)==clean[p] for p in clean if p not in pc),"overlay mutated a protected file")
        finally:
            for p in ffiles:p.unlink(missing_ok=True)
            for p,b in fc.items():p.write_bytes(b)
    finally:
        for p in pfiles:p.unlink(missing_ok=True)
        for p,b in pc.items():p.write_bytes(b)
    check(prior.snapshot(game)==clean and prior.snapshot(base)==before,"native candidate cleanup mismatch")
    scripts.write_bytes(old_scripts)
    hook.unlink()
    check(scripts.read_bytes()==old_scripts and not hook.exists(),"native probe left a hook")
    del r["nonce"]
    r.update(schema="galar-weald-v2-windows-dry-action-receipt-v1",commit=os.environ["GITHUB_SHA"],
             base_data_restored=True,installer=False,native_game_exe=True,predecessor_run=STAGE_RUN,
             detached_map_sha256=current["map_sha256"],compile_attempts=n,native_story_activation=False)
    receipt.write_text(json.dumps(r,indent=2)+"\n",encoding="utf8")
    print(MARKER,"native_actions=2 true_gate_denials=1 qa_override_only=true story_receipt=false saves=0 base_restored=true")

if __name__=="__main__":
    if len(sys.argv)!=8:
        raise SystemExit("usage: galar_weald_v2_windows.py BASE ART HOP_SOURCE ARCHIVE MESA DETACHED_RECEIPT OUTPUT")
    run(*map(Path,sys.argv[1:]))
