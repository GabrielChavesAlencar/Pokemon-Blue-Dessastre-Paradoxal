"""Verify pinned GitHub Actions JSON-only receipts for experimental MapID W07."""
import hashlib
import json
import statistics
import sys
import zipfile
from pathlib import Path

PINS = (
    (46696931125,15513273661,"a93ad387572dcfd43559f396d4b1e98ea49f2e95","241e8d763f0bdbceace5738bcd2d62e07eb9af4c7a65146354d7d5504925888e","mapid-w07a.json","mapid-lab-windows-matrix.yml"),
    (46701737706,15516978457,"007f2de7cbb6fb413ef5bc0b56bf6107c96259b4","c85461ac29edd7f457a997451b91871bbb62cb9375809ca6ffed56c4f7f6c257","mapid-w07b1.json","mapid-lab-windows-launcher-fixture.yml"),
    (46742342364,15539253319,"bd968d66bd1d51421ffbb186305269fb7f622e68","42831a1ff1f5b65ea422d2325365af58c09467375660684a45d926eed8bb2d46","mapid-w07b2d-high-continue.json","mapid-lab-windows-launcher-high-continue.yml"),
)
BRANCH="feature/mapid-blocos-regionais"
DONOR="ff6091b23603b3298ad72a7584b02a51e1d01c0e"
MARKER="MAPID_W07_WINDOWS_QA_OK"

def check(ok,why):
    if not ok: raise ValueError(why)

def zipped(root, pin):
    run, file, rev, digest, name, workflow = pin
    raw=(root/f"{file}.zip")
    status=json.loads((root/f"{run}.json").read_bytes())
    check(status["head_branch"]==BRANCH and status["head_sha"]==rev and
          status["status"]=="completed" and status["conclusion"]=="success" and
          status["path"].split("@")[0]==".github/workflows/"+workflow,"Run authority mismatch")
    listing=json.loads((root/f"{run}-artifacts.json").read_bytes())["artifacts"]
    matches=[a for a in listing if a["id"]==file and not a["expired"]]
    check(len(matches)==1 and matches[0]["digest"]=="sha256:"+digest,"Artifact is not bound to its run")
    check(0<raw.stat().st_size<2_000_000 and hashlib.sha256(raw.read_bytes()).hexdigest()==digest,"Wrong pinned ZIP bytes")
    with zipfile.ZipFile(raw) as z:
        check(z.namelist()==[name] and z.getinfo(name).file_size<5_000_000,"Not a JSON-only receipt")
        return json.loads(z.read(name))

def verify(root):
    a,b,c=map(lambda p:zipped(root,p),PINS)
    check(a["marker"]=="MAPID_W07A_WINDOWS_NATIVE_DIAGNOSTIC_MATRIX_OK" and
          b["marker"]=="MAPID_W07B1_WINDOWS_SEPARATE_LAUNCHER_FIXTURE_OK" and
          c["marker"]=="MAPID_W07B2D_WINDOWS_NATIVE_HIGH_COLD_CONTINUE_OK","Wrong phase acknowledgement")
    check((a["git_revision"],b["revision"],c["revision"])==tuple(p[2] for p in PINS) and
          a["donor"]==c["donor"]==DONOR and a["same_executable_sha256"]==c["native_engine_sha256"] and
          a["runner"]["arch"]=="X64" and a["runner"]["image_os"]=="win22","Donor or test runner identity mismatch")
    runs={(r["pair"],r["mode"]):r for r in a["runs"]}
    check(len(a["runs"])==len(runs)==6 and set(runs)=={(i,m) for i in (1,2,3) for m in ("baseline","extended")} and
          len({r["pid"] for r in runs.values()})==6,"Expected 3+3 separate native observations")
    keys={"boot_ns":lambda r:r["measurements"]["host_spawn_to_render_witness_ns"],
          "transfer_ns":lambda r:statistics.median(r["measurements"]["route"]["transfers_ns"]),
          "memory_bytes":lambda r:r["memory"]["boot"]["working_set_bytes"],
          "checkpoint_reload_ns":lambda r:r["measurements"]["route"]["checkpoint_reload_ns"]}
    public={"boot_ns":"host_spawn_to_render_witness_ns","transfer_ns":"native_transfer_median_ns",
            "memory_bytes":"boot_working_set_bytes","checkpoint_reload_ns":"native_checkpoint_reload_ns"}
    medians={}
    for mode in ("baseline","extended"):
        subset=[runs[(i,mode)] for i in (1,2,3)]
        high = 999 if mode=="baseline" else 10000
        check(all(r["measurements"]["route"]["trace"][-1]["position"]==[high,5,6] and
                  r["measurements"]["route"]["trace"][-1]["last_switch"] is True and
                  len(r["measurements"]["route"]["transfers_ns"])==4 for r in subset),"Wrong matrix checkpoint")
        medians[mode]={k:statistics.median(f(r) for r in subset) for k,f in keys.items()}
        check(all(v>0 and v==a["summary"]["median_of_three"][mode][public[k]] for k,v in medians[mode].items()),
              "Independent median inconsistent")
    check(all(medians["extended"][k]/medians["baseline"][k]<1.10 for k in keys),
          "Selected diagnostic medians regressed by 10% or more")
    ref=b["refusals"]
    check(set(ref)=={"arguments_cannot_select_save","environment_cannot_select_save","environment_cannot_spoof_roaming",
                     "legacy_install_name","direct_runtime","unowned_save_directory","junction_to_legacy"} and
          set(ref.values())=={"refused"} and all("Blue-MapID-Lab" in p for p in b["isolated_roots"].values()),
          "Launcher isolation refusal or roots changed")
    f,cp,p=c["fixture"],c["checkpoint"],c["lab_profile"]
    check(all(c[k] is True for k in ("no_preload","input_sent","save_slot_created","unrelated_synthetic_fixture_unchanged",
               "continue_visible","slot_unchanged_after_cold_continue")) and
          c["application_identity"]=={"org":"Blue-MapID-Lab","app":"QA-Native-Title"} and
          f["slot"]=="File A.rxdata" and f["generated_with"]=="native Game.save safe=true" and
          f["serialized_map_variant"]=="serialized-A" and
          f["map"]==cp["map"]==p["map"]==1000 and f["xy"]==cp["xy"]==[12,16] and
          p["serialized_map_sha256"]!=p["disk_only_map_sha256"] and
          f["generation_pid"]!=c["continue_selection"]["owned_native_pid"],"Real cold Continue or preserved slot was not proven")
    check(len(cp["samples"])>=4 and cp["samples"][-1]["elapsed_ms"]-cp["samples"][0]["elapsed_ms"]>=900,"Native field render not stable")
    for s in cp["samples"]:
        for name,n in (("left_disk_only",120),("right_disk_only",96)):
            g=s["checkpoint_map"]["groups"][name]
            check(g["match"] is True and g["anchors"]==n and g["matched"]>=.96*n and
                  g["negative_control_matches"]=={"serialized-A":0,"low-32":0},"Wrong on-disk visual witness")
    return {"status":MARKER,"evidence_runs":[r[0] for r in PINS],"median_of_three":medians,
            "scope":"synthetic Windows-only engine and launcher; paired diagnostic boot, one normal cold Map1000",
            "excluded":["Android","broader game performance","real user saves","production installer","release"]}

if __name__=="__main__":
    result=verify(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(MARKER,flush=True)
