"""G01W: repeat G01V's exact native chapter, then real Save and two stock Continue processes."""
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
MARKER="MAPID_GALAR_G01W_NATIVE_WEALD_SAVE_CONTINUE_OK"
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
        ('    BlueGalarG01R.checkpoint("g01v-native-rescue-and-one-five-ball-grant")',
         '    BlueGalarG01R.checkpoint("g01v-native-rescue-and-one-five-ball-grant")\n    g01w_native_save(hop,initial)'),
        ('[7023,7024].none?{|id|maps.key?(id)} && Dir.empty?(@saves),"Hop battle falsely mounted or completed Weald")',
         '[7023,7024].none?{|id|maps.key?(id)} && BlueGalarG01W.legal_warm_files?,"Hop battle falsely mounted or completed Weald")'),
        ('\\"created_saves\\":0,','\\"created_saves\\":#{BlueGalarG01W.names.size},'),
    )
    for old,new in edits:
        s=replace_one(s,old,new)
    return s.encode("utf8")+b"\n"+probe.read_bytes()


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
          proof["position"]==[7021,24,7] and proof["balls_after"]==proof["balls_before"]+5 and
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
        for mode,complete in (("weald_continue",True),("weald_alt_slot",False)):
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
                  r["duplicate_mom_denied"] is complete and r["balls"]==proof["balls_after" if complete else "balls_before"] and
                  r["stock_title_loads"]==1 and r["use_inputs"]==1 and r["left_inputs"]==(0 if complete else proof["native_autosaves"]) and
                  r["writes"]==0 and (r["position"]==[7021,24,7] if complete else r["position"]==proof["early_position"]),
                  "genuine Continue differs from the exact preceding native slot")
            pids.add(pid)
            check(exact_files(game,profile)==slots and
                  all(sha256(p.read_bytes()).hexdigest()==h for p,h in before.items()),
                  "native Continue rewrote local disposable bytes")
            public.append({k:x for k,x in r.items() if k not in ("nonce","mode")})
        return {"two_distinct_cold_processes":True,"native_stock_autosave_files":proof["native_autosaves"],"manual_file_writes":2,
                "native_manual_save_inputs":1,"cold_save_writes":0,"slot_bytes_unchanged":True,
                "file_a":public[0],"earlier_stock_auto_1":public[1],"disposable_slot_cleanup":True}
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
        '''            check(points.count("g01w-stock-early-autos-then-real-File-A-after-Mom")==1 and
                  points.index("g01v-native-rescue-and-one-five-ball-grant") <
                  points.index("g01w-stock-early-autos-then-real-File-A-after-Mom"),
                  "native manual Save missing after positive chapter")'''),
       ('    report.write_text(json.dumps(public,indent=2)+"\\n",encoding="utf8")',
        '''    allowed={"schema":"galar-g01w-native-weald-save-continue-v1","marker":W_MARKER,
             "commit":os.environ["GITHUB_SHA"],"predecessor_run":V_RUN,"predecessor_commit":V_HEAD,
             "native_game_exe":True,"base_restored":True,"installer":False,"stock_autosave_untouched":True,
             "chapter_completed":True,"cold_continue":True,"wild_blackout_tested":False,**persistence}
    report.write_text(json.dumps(allowed,indent=2)+"\\n",encoding="utf8")'''),
       ('    print(MARKER,"first_skwovet2=escaped rookidee2=escaped second_skwovet3=escaped "\n'
        '          "fog_native_fight=3 fog_abort=0 leon_native_return=true mom_pokeballs=5 duplicate_denied=true "\n'
        '          "zero_saves=true actual_blackout_unproven=true installer=false",flush=True)',
        '    print(W_MARKER,"stock-early-autos=verified manual-File-A=2 cold_continue_processes=2 mom_balls_delta=5 "\n'
        '          "no_cold_writes=true prior_slot_clean=true protected_cleanup=true installer=false",flush=True)'),
    )
    for old,new in edits:
        run_and_exe=replace_one(run_and_exe,old,new)
    return run_and_exe


def main(argv):
    check(len(argv)==15,"expected V's staging inputs, pinned V receipt and W output")
    args=list(map(Path,argv))
    previous=json.loads(v.prior.regular(args.pop(-2),args[-1].resolve().parent,16_000).read_bytes())
    check(previous.get("commit")==V_HEAD and previous.get("marker")==v.MARKER and
          all(previous.get(key) is True for key in ("native_game_exe","chapter_completed","fog_registered_no_legendary",
             "leon_rescue_native_tested","mother_gift_native_tested","base_restored")) and
          previous.get("mother_balls_once")==5 and previous.get("installer") is False,
          "exact G01V native No-save chapter receipt differs")
    code=overlay_v_host(v.pinned(V_PATH,"b55cb88b8c3fe1b400b44b2af6965213a6cab07b").decode("utf8"))
    namespace=dict(vars(v),__file__=__file__,assemble_runtime=assemble_runtime,resume=resume,
                   W_MARKER=MARKER,V_RUN=NATIVE_V_RUN,V_HEAD=V_HEAD)
    exec(compile(code,str(V_PATH)+":G01W-exact-stage-overlay","exec"),namespace)
    namespace["run"](*args)


if __name__=="__main__":
    main(sys.argv[1:])
