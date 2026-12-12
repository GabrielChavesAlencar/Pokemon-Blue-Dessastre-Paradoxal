"""G01X-A: stock File A/Continue between native rescue and first real Mom grant."""
from pathlib import Path
from hashlib import sha1, sha256
import json
import os
import re
import secrets
import sys

import galar_g01v_windows_weald_rescue as v
from galar_postwick_pilot import ROOT, check

V_HEAD="6fe69a3ab5853f4a096ed94f9ebb4e69d327a9bc"
MARKER="MAPID_GALAR_G01X_NATIVE_RESCUE_BEFORE_MOM_GATE_OK"
W_ANCESTOR="891f5dfbf14bddddeaf631ef7dc90df2f1c4175c"
W_RUN=49033227364
ROUTE_SOURCE="ef143c4154f6d99b51ef3fadb8ec10ed93cb4586"
V_PATH=Path(v.__file__).resolve()
NATIVE_V_RUN=49026418257
AUTOS=tuple(f"Auto {n}.rxdata" for n in range(1,4))
orig_assemble=v.assemble_runtime


def replace_one(s,old,new):
    check(s.count(old)==1, "Pinned source anchor differs: "+old[:120])
    return s.replace(old,new,1)


def assemble_runtime(probe):
    vprobe=V_PATH.with_suffix(".rb")
    v.pinned(vprobe,"89a6962b9621ccde236aa3de833ecd6cfedae48b")
    s=orig_assemble(vprobe).decode("utf8")
    edits=(
        ('      g01s_no_autosave_begin\n','      g01w_begin_walk\n'),
        ('      g01s_restore_autosave\n',''),
        ('    def save(*)\n      raise "shared title test forbids all saves"\n    end',
         '    def save(*args,**opts)\n      return super if BlueGalarG01W.save_route?(caller_locations(1,40),args,opts)\n      raise "unverified source for stock Save"\n    end'),
        ('BlueGalarFirstHopBattle.completion_receipt==hop && Dir.empty?(@saves) &&',
         'BlueGalarFirstHopBattle.completion_receipt==hop && BlueGalarG01W.legal_warm_files? &&'),
        ('[7023,7024].none?{|id|maps.key?(id)} && Dir.empty?(@saves),"Hop battle falsely mounted or completed Weald")',
         '[7023,7024].none?{|id|maps.key?(id)} && BlueGalarG01W.legal_warm_files?,"Hop battle falsely mounted or completed Weald")'),
        ('\\"created_saves\\":0,','\\"created_saves\\":#{BlueGalarG01W.names.size},'),
    )
    for old,new in edits:
        s=replace_one(s,old,new)
    start='         "native Leon return did not produce the same-owner rescue receipt")\n'
    end='    BlueGalarG01R.checkpoint("g01v-native-rescue-and-one-five-ball-grant")\n'
    check(s.count(start)==s.count(end)==1,"native rescue-before-Mom boundary moved")
    a=s.index(start)+len(start)
    b=s.index(end,a)+len(end)
    s=s[:a]+'    BlueGalarG01R.checkpoint("g01x-native-rescue-before-Mom")\n    g01x_native_save(hop,$bag.quantity(:POKEBALL))\n'+s[b:]
    provider=v.pinned(ROOT/"approved_r01_postweald/scripts/regions/GalarRoute01PostWealdSourceGate.rb",
                      "150cd7285f7d73eee42b8a1ee212c4ea278d13d4")
    return s.encode("utf8")+b"\n"+provider+b"\n"+probe.read_bytes()


def exact_files(game,profile):
    folder=profile/"saves"
    names=tuple(sorted(q.name for q in folder.iterdir()))
    check(folder.resolve()==folder and not folder.is_symlink() and 2<=len(names)<=4 and
          names==AUTOS[:len(names)-1]+("File A.rxdata",),
          "not exactly the manual and chronological disposable auto slots")
    slots=[v.prior.regular(folder/name,profile,20_000_000) for name in names]
    check(all(f.parent==folder and f.name==name for f,name in zip(slots,names)), "unexpected save scope")
    check(all(not (game/name).exists() and not (game/"Data"/name).exists() for name in names),
          "save exists outside the certified test profile")
    return slots


def resume(game,profile,compile_pid,warm_pid,exe):
    slots=exact_files(game,profile)
    before={p:sha256(p.read_bytes()).hexdigest() for p in slots}
    check(len(set(before.values()))==len(slots),"temporary slots are byte copies rather than independent stock saves")
    proof=json.loads(v.prior.regular(profile/"weald-saved.json",profile,2000).read_bytes())
    warm=json.loads(v.prior.regular(profile/"hop.json",profile,14000).read_bytes())
    check(proof["nonce"]==warm["nonce"] and proof["hop"]==warm["engine_decision"] and
          proof["position"]==[7000,1,30] and proof["balls_after"]==proof["balls_before"] and
          (proof["native_autosaves"],proof["native_manual_writes"],proof["native_save_inputs"])==(len(slots)-1,2,1) and
          warm["created_saves"]==len(slots) and len(proof["early_position"])==3 and
          proof["early_position"][0] in (7000,7011,7001,7021,7022) and
          proof["early_personal"] in (-1,proof["personal"]) and proof["early_hop"] in (-1,proof["hop"]),
          "same-run native Save witness disagrees with actual chapter")
    expected={f"BLUE_GALAR_W_{field.upper()}":str(proof[field])
              for field in ("owner","personal","hop","balls_before","balls_after","native_autosaves","early_personal","early_hop")}
    expected.update({f"BLUE_GALAR_W_EARLY_{key}":str(x) for key,x in zip(("MAP","X","Y"),proof["early_position"])})
    check(all(re.fullmatch(r"(?:-1|[0-9]{1,12})",val) for val in expected.values()),"invalid temporary identity")
    pids={compile_pid,warm_pid}
    print("G01W native warm Save verified exact bytes (no user files):",proof["native_autosaves"],"stock auto, 2 native File A writes",flush=True)
    public=[]
    try:
        for mode,complete in (("weald_continue",True),):
            try:
                pid,_,r=exe(game,profile,mode,mode+".json",secrets.token_hex(12),1,expected)
            except Exception:
                checkpoints=profile/(mode+"-frames.txt")
                if checkpoints.is_file():
                    observed=v.prior.regular(checkpoints,profile,40_000)
                    log=observed.read_text(encoding="utf-8",errors="replace")
                    compact=log if len(log)<6000 else log[:1800]+"\n[... repeats ...]\n"+log[-4000:]
                    print("G01W bounded cold diagnosis",mode,compact,flush=True)
                else:
                    print("G01W cold runtime did not reach its observer",mode,flush=True)
                raise
            check(pid not in pids and all(r[key] is True for key in ("same_owner","autosave_untouched")) and
                  (r["same_individual"] is (complete or proof["early_personal"]>=0)) and
                  (r["hop_present_as_saved"] is (complete or proof["early_hop"]>=0)) and
                  r["chapter_return"] is complete and r["mom_receipt"] is complete and
                  r["duplicate_mom_denied"] is complete and r["balls"]==proof["balls_before"]+5 and
                  r["rescue_only_on_load"] is True and r["post_mom_gate_eligible"] is True and
                  r["route_pages_mounted"] is False and
                  r["stock_title_loads"]==1 and r["use_inputs"]==1 and r["left_inputs"]==(0 if complete else proof["native_autosaves"]) and
                  r["writes"]==0 and (r["position"]==[7021,24,7] if complete else r["position"]==proof["early_position"]),
                  "genuine Continue differs from the exact preceding native slot")
            pids.add(pid)
            check(exact_files(game,profile)==slots and
                  all(sha256(p.read_bytes()).hexdigest()==h for p,h in before.items()),
                  "native Continue rewrote local disposable bytes")
            public.append({k:x for k,x in r.items() if k not in ("nonce","mode")})
        return {"distinct_cold_process":True,"native_stock_autosave_files":proof["native_autosaves"],"manual_file_writes":2,
                "native_manual_save_inputs":1,"cold_save_writes":0,"slot_bytes_unchanged":True,
                "file_a":public[0],"disposable_slot_cleanup":True}
    finally:
        # Remove only the two files generated here, and never outside the runner profile.
        after_slots=exact_files(game,profile)
        check(after_slots==slots and all(sha256(p.read_bytes()).hexdigest()==h for p,h in before.items()),
              "disposable slot checksum changed; refuse scoped cleanup")
        for p in slots:
            p.unlink()
        v.prior.no_saves(game,profile)


def overlay_v_host(source):
    # Reuse staging, immutable content validation and cleanup exactly as in
    # accepted V6. Below are the limited harness changes needed for saving.
    run_and_exe=source[source.index("def chapter_exe("):source.index('if __name__=="__main__":')]
    edits=(
       ('"g01v-native-", "g01v-wild-"))]',
        '"g01v-native-", "g01v-wild-", "g01w-"))]'),
       ("def chapter_exe(game,profile,mode,out,token,attempts):",
        "def chapter_exe(game,profile,mode,out,token,attempts,extra=None):"),
       ("    for i in range(1,attempts+1):", "    safe.update(extra or {})\n    for i in range(1,attempts+1):"),
       ("proc.wait(timeout=460)", "proc.wait(timeout=125 if mode.startswith(\"weald_\") else 460)"),
       ('r.get("created_saves")==0 and r.get("weald_completed") is True',
        'r.get("created_saves") in (2,3,4) and r.get("weald_completed") is True'),
       ('            prior.no_saves(game,variant)\n            check(not any', 
        '            persistence=resume(game,variant,cp,pid,chapter_exe)\n            prior.no_saves(game,variant)\n            check(not any'),
       ('''            check(points.count("detached-stock-step-autosave-in-disposable-process")==1 and
                  points.count("restored-stock-step-autosave-in-disposable-process")==1 and
                  points.index("detached-stock-step-autosave-in-disposable-process") <
                  points.index("g01v-native-rescue-and-one-five-ball-grant") <
                  points.index("restored-stock-step-autosave-in-disposable-process"),
                  "no disposable-only stock step autosave scope")''',
        '''            check(points.count("g01x-stock-real-File-A-after-Leon-before-Mom")==1 and
                  points.index("g01x-native-rescue-before-Mom") <
                  points.index("g01x-stock-real-File-A-after-Leon-before-Mom"),
                  "native manual Save missing between Leon and Mom")'''),
       ('    report.write_text(json.dumps(public,indent=2)+"\\n",encoding="utf8")',
        '''    allowed={"schema":"galar-g01x-native-rescue-before-mom-gate-v1","marker":W_MARKER,
             "commit":os.environ["GITHUB_SHA"],"predecessor_run":W_RUN,"predecessor_commit":W_ANCESTOR,
             "pinned_detached_route_source":ROUTE_SOURCE,
             "native_game_exe":True,"base_restored":True,"installer":False,"stock_autosave_untouched":True,
             "chapter_rescue":True,"cold_continue":True,"mom_first_grant_after_cold":True,"route01_gate_eligible":True,
             "route01_pages_mounted":False,"route01_pickups_tested":False,"encounters_tested":False,
             "wild_blackout_tested":False,**persistence}
    report.write_text(json.dumps(allowed,indent=2)+"\\n",encoding="utf8")'''),
       ('    print(MARKER,"first_skwovet2=escaped rookidee2=escaped second_skwovet3=escaped "\n'
        '          "fog_native_fight=3 fog_abort=0 leon_native_return=true mom_pokeballs=5 duplicate_denied=true "\n'
        '          "zero_saves=true actual_blackout_unproven=true installer=false",flush=True)',
        '    print(W_MARKER,"File-A-after-Leon-before-Mom=true cold_continue=1 first_native_Mom_balls=5 "\n'
        '          "repeat_Mom_denied=true real_gate_passed=true route_pages_mounted=false no_cold_writes=true installer=false",flush=True)'),
    )
    for old,new in edits:
        run_and_exe=replace_one(run_and_exe,old,new)
    return run_and_exe


def main(argv):
    check(len(argv)==15,"expected V staging inputs, pinned G01W receipt and G01X output")
    args=list(map(Path,argv))
    previous=json.loads(v.prior.regular(args.pop(-2),args[-1].resolve().parent,16_000).read_bytes())
    check(previous.get("commit")==W_ANCESTOR and previous.get("marker")=="MAPID_GALAR_G01W_NATIVE_WEALD_SAVE_CONTINUE_OK" and
          all(previous.get(key) is True for key in ("native_game_exe","chapter_completed","cold_continue",
             "base_restored","two_distinct_cold_processes","slot_bytes_unchanged")) and
          previous.get("manual_file_writes")==2 and previous.get("installer") is False and
          previous.get("file_a",{}).get("duplicate_mom_denied") is True and
          previous.get("earlier_stock_auto_1",{}).get("chapter_return") is False,
          "pinned G01W native paired-Continue receipt differs")
    import subprocess
    source=ROOT/"approved_r01_postweald"
    check(subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==ROUTE_SOURCE,
          "detached Galar route source must be exact")
    code=overlay_v_host(v.pinned(V_PATH,"b55cb88b8c3fe1b400b44b2af6965213a6cab07b").decode("utf8"))
    namespace=dict(vars(v),__file__=__file__,assemble_runtime=assemble_runtime,resume=resume,
                   W_MARKER=MARKER,W_RUN=W_RUN,W_ANCESTOR=W_ANCESTOR,ROUTE_SOURCE=ROUTE_SOURCE)
    exec(compile(code,str(V_PATH)+":G01X-exact-stage-overlay","exec"),namespace)
    # Reuse the exact hosted sandbox check with this new, isolated branch.
    # Never alter GITHUB_REF or relax the Windows/repo/temporary-path gates.
    inherited="refs/heads/qa/galar-approved-campaign-20261212"
    exact="refs/heads/qa/galar-g01x-native-route01-20261212"
    check(v.prior.BRANCH==inherited and os.getenv("GITHUB_REF")==exact,
          "G01X dedicated tested reference differs")
    v.prior.BRANCH=exact
    try:
        namespace["run"](*args)
    finally:
        v.prior.BRANCH=inherited


if __name__=="__main__":
    main(sys.argv[1:])
