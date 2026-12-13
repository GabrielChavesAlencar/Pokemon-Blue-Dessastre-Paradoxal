"""G01Y: sealed native Map7011 event compilation and actual post-Weald passage/items."""
from pathlib import Path
from hashlib import sha256
import json
import os
import re
import secrets
import sys

import galar_g01x_windows_rescue_before_mom as x
import galar_g01v_windows_weald_rescue as v
from galar_postwick_pilot import ROOT, check, loads, serialize

Y_MARKER="MAPID_GALAR_G01ZC_NATIVE_ROUTE1_DISPOSABLE_WILD_BATTLE_OK"
X_HEAD="9e071dc8fc266431637d352417e3f2c4c9e4331e"
X_RUN=49035391910
G01X_BRANCH="refs/heads/qa/galar-g01x-native-route01-20261212"
BASE="6b1aea56d138cc79dc30d2e4f5e50639ca12bc5fa1f247a45eac01e4c0144e07"
ROLE="fdca4ef667c4db9cec85ea57a815d530b3404a1f44a34eee81f451d7c0f3360c"
ITEMS="5aa8e54e8bbe1c6c928dab0f0b4073227ebc2ceb"
SEALED_NATIVE="c06db2a3b17723c032914b04c1255d9109255b2483071b3e6ab62499bbb798b5"
SEALED_BIND="bf931c3d1016cc23f8d144dd774df508d7fa6d95e8d2b108c36775ab50a49516"
XB=Path(x.__file__).resolve()
old_assemble=x.assemble_runtime
old_overlay=x.overlay_v_host
SOURCE_IDS=(
    ("south_potion",7261,21,20,21,19,2),
    ("east_paralyze_heal",7262,25,12,26,12,4),
)
CELLS={7261:(21,20),7262:(25,12),7263:(13,16),7264:(14,16),7265:(15,16)}
NAMES={7261:"GALAR_R01_POTION_SOUTH",7262:"GALAR_R01_PARALYZE_HEAL_EAST",
       **{i:f"GALAR_R01_WOOLOO_{i}" for i in (7263,7264,7265)}}


def sha(raw):
    return sha256(raw).hexdigest()


def once(s,a,b):
    check(s.count(a)==1,"G01Y pinned upstream anchor moved: "+a[:115])
    return s.replace(a,b,1)


def assemble(probe):
    script=old_assemble(XB.with_suffix(".rb")).decode("utf8")
    script=once(script,'    mode=ENV.fetch("BLUE_GALAR_L_MODE")\n    return g01w_warm unless',
      '    mode=ENV.fetch("BLUE_GALAR_L_MODE")\n    return BlueGalarG01Y.seal if mode=="route_seal"\n    return g01w_warm unless')
    script=once(script,'      walk(17,0)\n      drive(8,[7001,16,46])',
      '      g01y_early_26\n      drive(8,[7001,16,46])')
    script=once(script,'      BlueGalarG01R.checkpoint("g01x-stock-Continue-rescue-before-Mom-first-grant-and-dual-gate")',
      '      BlueGalarG01R.checkpoint("g01x-stock-Continue-rescue-before-Mom-first-grant-and-dual-gate")\n      g01y_late_route')
    a=r'\"rescue_only_on_load\":true,\"post_mom_gate_eligible\":true,\"route_pages_mounted\":false,'
    b=r'\"rescue_only_on_load\":true,\"post_mom_gate_eligible\":true,\"route_pages_mounted\":true,'
    script=once(script,a,b)
    script=once(script,r'\"duplicate_mom_denied\":true,\"position\":#{pos.inspect.gsub('+"' ','')"+r'},',
      r'\"duplicate_mom_denied\":true,\"map_sha256\":\"#{@g01y_digest}\",\"early_dry_steps\":26,\"late_bypass_steps\":44,'+
      r'\"late_grass_steps\":#{@g01y_grass_steps},\"potion_once\":1,\"paralyze_heal_once\":2,\"position\":#{pos.inspect.gsub('+"' ','')"+r'},')
    script=once(script,r'\"late_grass_steps\":#{@g01y_grass_steps},',
        r'\"late_grass_steps\":#{@g01y_grass_steps},\"boundary_checked\":#{@g01za_dry && @g01za_grass},\"native_step_observed\":#{@g01zb_step==true},\"turn_distinct_observed\":#{@g01zb_turn==true},\"qa_native_wild_battle\":#{@g01zc_hidden==true},\"hidden_selected_level\":#{@g01zc_selected_level},\"hidden_effective_level\":#{@g01zc_effective_level},')
    detached=probe.with_name("galar_g01za_detached_encounter_scope.rb").read_bytes()
    check(v.blob(detached)=="2e9a4c8278929d54ad23510193f94b195ef81f20","Detached unsigned method source changed")
    return script.encode("utf8")+b"\n"+detached+b"\n"+(
        ROOT/"qa/mapid_lab/galar_g02a_route01_native_events.rb").read_bytes()+b"\n"+probe.read_bytes()


def page_check(page,condition,graphic,command):
    obj=page.attrs
    p=obj["@condition"].attrs
    pgraphic=obj["@graphic"].attrs
    check(bool(p["@self_switch_valid"])==(condition is not None) and
          (condition is None or p["@self_switch_ch"]==condition.encode()) and
          all(not val for key,val in p.items() if key.endswith("_valid") and key!="@self_switch_valid") and
          pgraphic["@character_name"]==graphic.encode() and obj["@trigger"]==0 and
          obj["@through"] is (not graphic),
          "native sealed page condition, picture, or collision differs")
    commands=obj["@list"]
    check([c.attrs["@code"] for c in commands]==([355,0] if command else [0]) and
          (not command or commands[0].attrs["@parameters"]==[command.encode()]),
          "native sealed page defines an unexpected program")


def seal_map(raw,base,native_before):
    original,unmodified,compiled=map(loads,(base,native_before,raw))
    a,u,b=original.attrs,unmodified.attrs,compiled.attrs
    for phase,left,right in (("mounted→native no events",a,u),("native no events→native five events",u,b)):
        differ={k:(type(left.get(k)).__name__,type(right.get(k)).__name__)
                for k in sorted(left.keys()|right.keys()) if k!="@events" and
                  (k not in left or k not in right or left[k]!=right[k])}
        print("G01Y serialized exact preimage comparison",phase,"diff",differ,
              "left ids",sorted(left.get("@events",{})),"right ids",sorted(right.get("@events",{})),flush=True)
        if "@data" in differ:
            l=left["@data"]; r=right["@data"]
            print("G01Y Table payload header and byte hashes",l.data[:20].hex(),r.data[:20].hex(),
                  sha(l.data),sha(r.data),flush=True)
        check(not differ,"native sealed route changed these named non-event fields: "+repr(differ))
    check(original.name==unmodified.name==compiled.name=="RPG::Map" and
          not a["@events"] and not u["@events"] and not b["@encounter_list"] and
          [b["@width"],b["@height"]]==[30,26] and b["@tileset_id"]==a["@tileset_id"] and
          set(b["@events"])==set(CELLS),"native route seal changed map class, role, IDs or encounters")
    for number,event in b["@events"].items():
        row=event.attrs
        check(event.name=="RPG::Event" and row["@id"]==number and
              (row["@x"],row["@y"])==CELLS[number] and row["@name"]==NAMES[number].encode(),
              "native event is not at its exact sourced location")
        pages=row["@pages"]
        item={7261:"south_potion",7262:"east_paralyze_heal"}.get(number)
        active=(f"BlueGalarRoute01NativePages.pickup!(:{item}, self)" if item else
                "BlueGalarRoute01NativePages.wooloo!(self)" if number==7264 else None)
        check(len(pages)==(3 if item else 2),"wrong number of gated pages")
        page_check(pages[0],None,"",None)
        page_check(pages[1],"A","Object ball" if item else "Followers/WOOLOO",active)
        if item:
            page_check(pages[2],"B","",None)
    return sha(raw)


def source_for_seal(path,pin=None):
    source=v.pinned(path,ITEMS).decode("utf8")
    source=once(source,'      require "digest"\n','')
    source=once(source,"      Digest::SHA256.hexdigest(",
                       "      BlueGalarG01Y.sha256(")
    if pin:
        revision,digest=pin
        check(all(re.fullmatch(r"[0-9a-f]{64}",text) for text in pin),"invalid independent mount pins")
        source=once(source,"  REVISION_PINS = {}.freeze",
                    f'  REVISION_PINS = {{"{revision}"=>"{digest}"}}.freeze')
    return source.encode("utf8")


def y_prepare_seal(game,profile,compile_pid,exe):
    data=game/"Data"; route=data/"Map7011.rxdata"; original=route.read_bytes()
    roles=(data/"Tilesets.rxdata").read_bytes()
    logical_base=loads(original)
    physical_slot=logical_base.attrs["@tileset_id"]
    pinned_stock_count=len(loads((ROOT/"game/Data/Tilesets.rxdata").read_bytes()))
    check(physical_slot==pinned_stock_count+1,"R01 was not the exact second appended opening role")
    role=loads(roles)[physical_slot]
    check(role.attrs["@id"]==physical_slot and role.attrs["@tileset_name"]==b"QA_Galar_Peer_7011",
          "wrong native R01 catalog slot/name")
    # tri.mount remaps only these ordinals when appending to the stock catalog.
    # All normalized Map and Tileset structs must match the detached pinned bytes.
    logical_base.attrs["@tileset_id"]=2
    role.attrs["@id"]=2
    check(sha(serialize(logical_base))==BASE and sha(serialize(role))==ROLE,
          "normalized R01 geometry or role differs from the exact approved recipe")
    for graphic,digest in (("Object ball.png","75bea291f75b6ce2ba9c03fd93cc9c060a9b9e7b"),
                           ("Followers/WOOLOO.png","a84305320f8b42240387b7cb2b1a2a10d86ea58f")):
        v.pinned(v.prior.regular(game/"Graphics/Characters"/graphic,game,500_000),digest)
    env={"BLUE_GALAR_Y_TILE_CATALOG":sha(roles),"BLUE_GALAR_Y_ROLE_SLOT":str(physical_slot),
         "BLUE_GALAR_Y_MOUNTED_BASE":sha(original)}
    print("G01Y native physical role slot and normalized pinned preimages agreed",physical_slot,flush=True)
    source=ROOT/"scripts/regions/GalarRoute01Pickups.rb"
    plain_src=profile/"g01y-pickups-plain.rb"
    rawfile=profile/"g01y-Map7011-candidate.rxdata"
    roundtrip=profile/"g01y-Map7011-native-roundtrip.rxdata"
    check(not any(p.exists() for p in (plain_src,rawfile,roundtrip)),"unexpected native Route 1 staging files")
    with plain_src.open("xb") as f:f.write(source_for_seal(source))
    try:
        seal_pid,_,native=exe(game,profile,"route_seal","route_seal.json",secrets.token_hex(12),1,env)
        check(seal_pid!=compile_pid and native["map"]==7011 and
              native["events"]==sorted(CELLS),"native seal process/evidence not distinct")
        candidate=v.prior.regular(rawfile,profile,500_000)
        raw=candidate.read_bytes()
        before_native=v.prior.regular(roundtrip,profile,500_000).read_bytes()
        revision=seal_map(raw,original,before_native)
        binding=sha(("\n".join(["7011",revision]+[",".join(map(str,row)) for row in SOURCE_IDS])).encode())
        check(native["native_sha256"]==revision==SEALED_NATIVE and native["binding_sha"]==binding==SEALED_BIND and
              route.read_bytes()==original,"native and independently inspected R01 digests differ")
        print("G01Y host independently locked native Map7011, role, 5 pages and binding",revision,binding,flush=True)
        return {"raw":raw,"revision":revision,"binding":binding,"original":original,"roles":roles,
                "armed":source_for_seal(source,(revision,binding)),"env":env,"pid":seal_pid}
    finally:
        check(route.read_bytes()==original and (data/"Tilesets.rxdata").read_bytes()==roles,
              "independent sealer changed native map or role catalog")
        for f in (plain_src,rawfile,roundtrip):
            if f.is_file() and not f.is_symlink() and f.resolve().parent==profile:
                f.unlink()
        v.prior.no_saves(game,profile)


def y_resume(game,profile,compile_pid,warm_pid,exe,staged):
    slots=x.exact_files(game,profile)
    before={s:sha(s.read_bytes()) for s in slots}
    proof=json.loads(v.prior.regular(profile/"weald-saved.json",profile,2000).read_bytes())
    warm=json.loads(v.prior.regular(profile/"hop.json",profile,14000).read_bytes())
    check(len(set(before.values()))==len(slots) and
          proof["nonce"]==warm["nonce"] and proof["hop"]==warm["engine_decision"] and
          proof["position"]==[7000,1,30] and proof["balls_after"]==proof["balls_before"] and
          (proof["native_autosaves"],proof["native_manual_writes"],proof["native_save_inputs"])==(len(slots)-1,2,1),
          "G01Y requires the genuine saved pre-Mom slot, not a reconstructed receipt")
    cp=(profile/"home-checkpoints.txt").read_text(encoding="ascii").splitlines()
    check(cp.count("g01y-early-native-dry-26-no-actors")==1 and
          cp.count("g01x-stock-real-File-A-after-Leon-before-Mom")==1,
          "early 26-cell walk or true rescue file not observed")
    data=game/"Data"; route=data/"Map7011.rxdata"
    original,roles,revision,binding,seal_pid=(staged[k] for k in ("original","roles","revision","binding","pid"))
    check(route.read_bytes()==original and (data/"Tilesets.rxdata").read_bytes()==roles,
          "warm game altered sealed route preimage before cold play")
    rawfile,armed_src=(profile/name for name in ("g01y-Map7011-candidate.rxdata","g01y-pickups-pinned.rb"))
    env=dict(staged["env"],BLUE_GALAR_Y_MAP=revision,BLUE_GALAR_Y_BIND=binding,
             BLUE_GALAR_Y_PICKUP_SRC=sha(staged["armed"]))
    with rawfile.open("xb") as f:f.write(staged["raw"])
    with armed_src.open("xb") as f:f.write(staged["armed"])
    try:
        for f in ("owner","personal","hop","balls_before","balls_after","native_autosaves","early_personal","early_hop"):
            env["BLUE_GALAR_W_"+f.upper()]=str(proof[f])
        env.update({f"BLUE_GALAR_W_EARLY_{key}":str(val) for key,val in zip(("MAP","X","Y"),proof["early_position"])})
        print("G01Y host independently locked native Map7011, role, 5 pages and binding",revision,binding,flush=True)
        try:
            cold_pid,_,r=exe(game,profile,"weald_continue","weald_continue.json",secrets.token_hex(12),1,env)
        except Exception:
            log=profile/"weald_continue-frames.txt"
            if log.is_file():
                q=v.prior.regular(log,profile,65_000).read_text(encoding="utf8",errors="replace")
                print("G01Y native cold trace",q[:4000],"\n".join(line for line in q.splitlines() if "g01zc" in line or "native-battle-" in line),q[-7000:],flush=True)
            raise
        check(cold_pid not in (compile_pid,warm_pid,seal_pid) and
              all(r[k] is True for k in ("same_owner","same_individual","rescue_only_on_load",
                  "post_mom_gate_eligible","route_pages_mounted","duplicate_mom_denied","autosave_untouched")) and
              r["boundary_checked"] is True and r["native_step_observed"] is True and r["turn_distinct_observed"] is True and r["qa_native_wild_battle"] is True and r["hidden_selected_level"]==2 and r["hidden_effective_level"]==3 and r["chapter_return"] is True and r["mom_receipt"] is True and
              r["stock_title_loads"]==1 and r["writes"]==0 and
              r["balls"]==proof["balls_before"]+5 and r["map_sha256"]==revision and
              r["potion_once"]==1 and r["paralyze_heal_once"]==2 and
              r["early_dry_steps"]==26 and r["late_bypass_steps"]==44 and r["late_grass_steps"]>0 and
              r["position"]==[7011,21,19] and route.read_bytes()==original and
              (data/"Tilesets.rxdata").read_bytes()==roles,
              "G01Y actual cold route did not produce the sealed exact roles, native pass or unique item gains")
        return {"file_a":{k:val for k,val in r.items() if k not in ("nonce","mode")},
                "map":7011,"native_pages_mounted":5,"native_map_sha256":revision,"role_sha256":ROLE,
                "binding_sha256":binding,"pre_mom_file_a":True,"stock_native_save_writes_to_file_a":2,
                "native_items":{"POTION":1,"PARALYZEHEAL":2},"same_disposable_slot":True,
                "wild_encounters_enabled":False,"sonia_gate_enabled":False,
                "only_late_route_test_stock_auto_scoped_and_restored":True,"cleanup_verified":True}
    finally:
        if route.read_bytes()!=original:
            route.write_bytes(original)
        check(slots==x.exact_files(game,profile) and all(sha(p.read_bytes())==h for p,h in before.items()),
              "cold Route 1 changed disposable save files; refuse claimed cleanup")
        for file in slots:file.unlink()
        for f in (armed_src,rawfile):
            if f.is_file() and not f.is_symlink() and f.resolve().parent==profile:
                f.unlink()
        v.prior.no_saves(game,profile)


def overlay(src):
    s=old_overlay(src)
    s=once(s,"    genuine=[]\n    try:", "    staged_route=y_prepare_seal(game,profile,cp,chapter_exe)\n    genuine=[]\n    try:")
    s=once(s,"persistence=resume(game,variant,cp,pid,chapter_exe)",
           "persistence=resume(game,variant,cp,pid,chapter_exe,staged_route)")
    s=once(s,'proc.wait(timeout=125 if mode.startswith("weald_") else 460)',
           'proc.wait(timeout=250 if mode.startswith("weald_") or mode=="route_seal" else 460)')
    s=once(s,'"schema":"galar-g01x-native-rescue-before-mom-gate-v1"',
           '"schema":"galar-g01zc-native-route01-disposable-wild-battle-v1"')
    s=once(s,'"predecessor_run":W_RUN,"predecessor_commit":W_ANCESTOR,',
           '"predecessor_run":49035391910,"predecessor_commit":"9e071dc8fc266431637d352417e3f2c4c9e4331e",')
    s=once(s,'"route01_pages_mounted":False,"route01_pickups_tested":False,"encounters_tested":False,',
           '"route01_pages_mounted":True,"route01_pickups_tested":True,"encounters_tested":False,"disposable_hidden_battle_witness":True,"hidden_selected_level":persistence["file_a"]["hidden_selected_level"],"hidden_effective_level":persistence["file_a"]["hidden_effective_level"],"production_encounters_activated":False,')
    s=once(s,'"repeat_Mom_denied=true real_gate_passed=true route_pages_mounted=false no_cold_writes=true installer=false",flush=True)',
           '"phase=Route1 actors=5 early=26 late=44 Potion=1 ParalyzeHeal=2 duplicate_denied=true no_cold_writes=true installer=false",flush=True)')
    return s


def main(argv):
    check(len(argv)==16,"expected exact inherited G01X staging inputs plus accepted native G01X receipt")
    check(v.blob(XB.read_bytes())=="ccfd548ab1cbde41e8b976c7cc46c3bc8b165c7e" and
          v.blob(XB.with_suffix(".rb").read_bytes())=="9b27cef53efe6cec8817be7ecd96a854353595f5",
          "G01X exact native bridge source changed")
    receipt=Path(argv.pop(-2)); out=Path(argv[-1])
    p=json.loads(v.prior.regular(receipt,out.resolve().parent,16_000).read_bytes())
    check(p.get("commit")==X_HEAD and p.get("marker")==x.MARKER and
          all(p.get(k) is True for k in ("native_game_exe","base_restored","cold_continue","mom_first_grant_after_cold","route01_gate_eligible")) and
          p.get("route01_pages_mounted") is False and p.get("installer") is False,
          "exact accepted G01X rescue-before-Mom proof differs")
    x.assemble_runtime=lambda _: assemble(Path(__file__).with_suffix(".rb"))
    x.resume=y_resume
    v.y_prepare_seal=y_prepare_seal
    x.overlay_v_host=overlay
    x.MARKER=Y_MARKER
    x.main(argv)


if __name__=="__main__":
    main(sys.argv[1:])
