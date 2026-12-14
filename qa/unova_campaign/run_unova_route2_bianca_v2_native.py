"""Prove the real BW1 Bianca battle in the approved Route 2 V2 QA copy."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess

from audit_unova_route2_next_batch import audit
from run_unova_approved_opening_batch import native
from mount_unova_r01_v5 import need

HERE = Path(__file__).parent
MARKER = "UNOVA_APPROVED_ROUTE2_BIANCA_LOSS_WIN_REOPEN_OK"


def main_code(callbacks,story):
    field=(HERE.parent/"mapid_lab/unova_lab_native_fieldwork.rb").read_text("utf-8")
    helper=field[:field.index("  def self.run(config)")]+ "end\n"
    for mod in ("UnovaApprovedAccumulaRasterQA", "UnovaApprovedRoute2RasterQA"):
        hook=f"Spriteset_Map.prepend({mod})\n"
        need(callbacks.count(hook)==1,"Unexpected QA renderer hook")
        callbacks=callbacks.replace(hook,"")
    probe=(HERE/"unova_approved_route2_bianca_native_probe.rb").read_text("utf-8")
    return (callbacks+"\n"+helper+"\n"+story+"\n"+probe).encode("utf-8")

def run(stock,mesa,receipt,archive):
    runner=Path(os.environ["RUNNER_TEMP"]).resolve()
    stock=stock.resolve(strict=True)
    need(os.name=="nt" and os.getenv("GITHUB_ACTIONS")=="true" and
        os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-unova-campaign-unified" and
        os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
        stock==runner/"blue-mapid-donor" and receipt.parent.resolve()==runner and not receipt.exists(),
        "Only disposable Unova Windows QA")
    need(subprocess.check_output(["git","-C",str(stock),"rev-parse","HEAD"],text=True).strip()==native.DONOR,
         "Unexpected pinned donor")
    original={p:sha256(p.read_bytes()).hexdigest() for p in (stock/"Data").glob("Map*.rxdata")
              if re.fullmatch(r"Map[0-9]+\.rxdata",p.name)}
    need(len(original)==207,"Unexpected stock map count")
    work=runner/"blue-unova-route2-v2-work"
    audit(stock,work,archive)
    road=work/"road"
    overlay=road/"opening-overlay"
    base=road/"route-baseline/pilot/Graphics/Tilesets"/(native.NAME+".png")
    graphic=stock/"Graphics/Tilesets"/base.name
    need(not graphic.exists(),"Would overwrite donor pilot atlas")
    shutil.copyfile(base,graphic)
    installed={}
    for f in overlay.rglob("*"):
        if not f.is_file(): continue
        rel=f.relative_to(overlay).as_posix()
        if rel=="Data/Scripts.rxdata": continue
        out=stock/rel
        raw=f.read_bytes()
        if rel.startswith("Graphics/Characters/"):
            need(out.is_file() and out.read_bytes()==raw,"A QA sprite would overwrite original art")
            continue
        need(rel in native.CONTROL or not out.exists(),"Would overwrite donor file: "+rel)
        out.parent.mkdir(parents=True,exist_ok=True)
        out.write_bytes(raw)
        installed[rel]=raw
    for name in ("opengl32.dll","libglapi.dll","libgallium_wgl.dll"):
        src=mesa/"x64"/name
        if src.is_file(): shutil.copy2(src,stock/name)
    need((stock/"opengl32.dll").is_file(),"Verified Mesa missing")
    profile=runner/"blue-unova-route2-bianca-profile"
    profile.mkdir()
    for n in ("appdata","localappdata","saves"): (profile/n).mkdir()
    script=stock/"Data/Scripts.rxdata"
    script.write_bytes(native.patch(script.read_bytes(),main_code((road/"route2-qa-source.rb").read_text("utf-8"),
        (road/"route-baseline/pilot/Data/blue-mapid-ur03-story.rb").read_text("utf-8"))))
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN","SECRET"))}
    env.update(BLUE_MAPID_PROFILE=str(profile),BLUE_MAPID_NONCE=nonce,APPDATA=str(profile/"appdata"),
               LOCALAPPDATA=str(profile/"localappdata"),USERPROFILE=str(profile),GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    with (profile/"native.log").open("xb") as log:
        rc=subprocess.run([str(stock/"Game.exe")],cwd=stock,env=env,stdin=subprocess.DEVNULL,stdout=log,
                          stderr=subprocess.STDOUT,timeout=300,check=False).returncode
    witness=profile/"proof.txt"
    if rc!=0 or not witness.is_file():
        stage=profile/"error.txt"
        if not stage.is_file(): stage=profile/"stage.txt"
        raise RuntimeError("Route 2 Bianca Windows QA failed: "+(stage.read_text("utf-8",errors="replace") if stage.is_file() else str(rc)))
    values=witness.read_text(encoding="utf-8").splitlines()
    need(values==[nonce,MARKER,"2,1","4047,51,1"],"Incomplete native Bianca witness")
    need(all(sha256(p.read_bytes()).hexdigest()==v for p,v in original.items()) and
         all((stock/rel).read_bytes()==raw for rel,raw in installed.items()),"Stock or candidate inputs changed")
    receipt.write_text(json.dumps({"marker":MARKER,"native_map":4047,"decisions":[2,1],
        "north_closed_after_reopen":True,"campaign_changed":False,"user_saves_used":False},
        indent=2)+"\n",encoding="utf-8")
    print(MARKER)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--probe-preflight",type=Path)
    for n in ("stock","archive","mesa","receipt"): p.add_argument("--"+n,type=Path)
    a=p.parse_args()
    if a.probe_preflight:
        road=a.probe_preflight
        target=road/"route2-bianca-native-main.rb"
        target.write_bytes(main_code((road/"route2-qa-source.rb").read_text("utf-8"),
             (road/"route-baseline/pilot/Data/blue-mapid-ur03-story.rb").read_text("utf-8")))
        subprocess.run(["ruby","-c",str(target)],check=True)
    else:
        need(all((a.stock,a.mesa,a.receipt,a.archive)),"Incomplete Windows QA paths")
        run(a.stock,a.mesa,a.receipt,a.archive)
