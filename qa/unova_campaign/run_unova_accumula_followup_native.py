"""Run the seven-art corridor with an explicit Accumula live raster witness."""
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path

from run_unova_approved_opening_batch import MOUNTS, native, packed
from mount_unova_r01_v5 import need
from mount_unova_accumula_raster_static import SCRIPT
from prepare_unova_accumula_followup import audit
from stage import serialize

def run(stock,mesa,receipt,archive):
    runner=Path(os.environ["RUNNER_TEMP"]).resolve()
    stock=stock.resolve(strict=True)
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and stock.parent==runner,
         "Only the isolated Windows QA runner")
    work=runner/"blue-unova-accumula-followup"
    audit(stock,work,archive)
    candidate=work/"candidate"
    old=candidate/"route-baseline/pilot"
    overlay=candidate/"opening-overlay"
    report=json.loads((candidate/"accumula-raster-receipt.json").read_text())
    need(report["mounts"]==sorted(MOUNTS+[4005]) and len(report["chunks"])==9,"Approved corridor changed")
    base_stage=native.stage
    _,cfg0=base_stage(stock,runner/"blue-unova-accumula-config-source")
    cfg=deepcopy(cfg0)
    doors={(d["source"],d["event"]):d for d in cfg["doors"]}
    for src,eid,x,y,dst,ax,ay in report["links"]:
        d=doors[src,eid]
        need(d["destination"]==dst,"A transfer changed destination")
        d.update(threshold=[x,y],arrival=[ax,ay])
    from mount_unova_r01_v5 import geo
    gx,gy=geo()["gauge"]["draft"]
    cfg["fieldwork"]["check_in"]["approach"]=[9,9]
    cfg["fieldwork"]["deliver_report"]["approach"]=[10,17]
    cfg["fieldwork"]["read_gauge"]["approach"]=[gx,gy+1]
    cfg["v5_grass"]=[54,10]
    def stage(_stock,_out):
        files={rel:(old/rel).read_bytes() for rel in (
            "Data/MapInfos.rxdata","Data/blue-mapid-ur03-story.rb","PBS/encounters_blue_mapid_ur03.txt",
            "Graphics/Tilesets/"+native.NAME+".png")}
        required={"Data/Tilesets.rxdata",*(f"Data/Map{i}.rxdata" for i in range(4000,4007))}
        for f in overlay.rglob("*"):
            if not f.is_file(): continue
            rel=f.relative_to(overlay).as_posix()
            if rel=="Data/Scripts.rxdata": continue  # Rebuilt from pinned original in the existing harness.
            need(rel in required or rel.startswith(("Graphics/Tilesets/","Graphics/Pictures/UnovaAccumulaQA/")),
                 "Unexpected candidate file "+rel)
            files[rel]=f.read_bytes()
        need(required<=files.keys() and len([k for k in files if "Graphics/Pictures/" in k])==9,
             "Incomplete raster payload")
        files[native.CFG]=serialize(packed(cfg))
        return files,deepcopy(cfg)
    base_patch=native.patch
    probe=Path(__file__).with_name("unova_accumula_live_probe.rb").read_bytes()
    def patch(stock_script,code):
        # Native Main remains the only entry point; the disposable layer loads
        # just before it, after the stock Spriteset_Map class is defined.
        raster=SCRIPT.read_bytes().replace(b"\\r\\n",b"\\n")
        monitor=probe.replace(b"\\r\\n",b"\\n")
        code=code.replace(b"\\r\\n",b"\\n")
        early=b"Spriteset_Map.prepend(UnovaApprovedAccumulaRasterQA)\\n"
        start=b"  PluginManager.runPlugins\\n"
        need(raster.count(early)==1 and code.count(start)==1,
             "Plugin boot or raster installation shape drifted")
        # Event Indicators aliases initialize while plugins boot. Prepending
        # before that captures the wrapper as its own alias and recurses.
        raster=raster.replace(early,b"",1)
        install=(b"  Spriteset_Map.prepend(UnovaApprovedAccumulaRasterQA)\\n"
                 b"  Spriteset_Map.prepend(UnovaAccumulaLiveProbe)\\n"
                 b"  Scene_Map.prepend(UnovaAccumulaSceneCapture)\\n")
        code=code.replace(start,start+install,1)
        return base_patch(stock_script,raster+b"\\n"+monitor+b"\\n"+code)
    extra={"approved_mounts":report["mounts"],"pages":9,"campaign_story_flags_not_bound":True}
    native.stage=stage
    native.patch=patch
    native.apply_approved_v5=lambda *_:extra
    native.run(stock,mesa,receipt,approved=archive)
    profile=runner/"blue-mapid-ur03-profile"
    witness=(profile/"accumula-raster.txt").read_text(encoding="ascii").splitlines()
    parts=[line.split() for line in witness]
    seen=[list(map(int,x[1:])) for x in parts if x[0]=="screen"]
    need(len(seen)>=2 and len({tuple(x[:2]) for x in seen})>=2 and
         sum(1 for x in parts if x[0]=="dispose")>=2,"Missing live Accumula raster or cleanup evidence")
    result=json.loads(receipt.read_text(encoding="utf-8"))
    result.update(marker="UNOVA_ACCUMULA_SEVENTH_DRAWING_NATIVE_OK",accumula_live_pixel_samples=seen)
    receipt.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(result["marker"],"seven redraws, 12 crossings, 2 disposable reloads, screen and sprite cleanup")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("stock","archive","mesa","receipt"): p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    run(a.stock,a.mesa,a.receipt,a.archive)
