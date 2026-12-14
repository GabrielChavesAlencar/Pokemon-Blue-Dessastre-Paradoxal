"""Prove the guarded passage between the approved Route 2 and Striaton meshes."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess

from mount_unova_approved_route2_striaton_seam import bind
from run_unova_approved_opening_batch import native
from mount_unova_r01_v5 import need

HERE = Path(__file__).parent
MARKER = "UNOVA_APPROVED_ROUTE2_STRIATON_SEAM_NATIVE_OK"


def main_code(work):
    road=work/"route/road"
    callbacks=(road/"route2-qa-source.rb").read_text("utf-8")+"\n"+(work/"striaton/pair.rb").read_text("utf-8")
    modules=("UnovaApprovedAccumulaRasterQA","UnovaApprovedRoute2RasterQA",
             "UnovaGeometry4066RasterQA","UnovaGeometry4067RasterQA")
    for mod in modules:
        hook=f"Spriteset_Map.prepend({mod})\n"
        need(callbacks.count(hook)==1,"Unexpected QA renderer hook")
        callbacks=callbacks.replace(hook,"")
    field=(HERE.parent/"mapid_lab/unova_lab_native_fieldwork.rb").read_text("utf-8")
    helper=field[:field.index("  def self.run(config)")]+ "end\n"
    story=(road/"route-baseline/pilot/Data/blue-mapid-ur03-story.rb").read_text("utf-8")
    gate=(work/"gate.rb").read_text("utf-8")
    probe=(HERE/"unova_approved_route2_striaton_seam_native_probe.rb").read_text("utf-8")
    return ("\n".join((callbacks,helper,story,gate,probe))+"\n").encode("utf-8")


def payload(work):
    road=work/"route/road/opening-overlay"
    items={f.relative_to(road).as_posix():f.read_bytes() for f in road.rglob("*")
           if f.is_file() and f.relative_to(road).as_posix()!="Data/Scripts.rxdata"}
    seam=work/"seam-data"
    expected={"Map4047.rxdata","Map4066.rxdata","Map4067.rxdata","MapInfos.rxdata","Tilesets.rxdata"}
    need({f.name for f in seam.iterdir() if f.is_file()}==expected,"Unexpected seam data inventory")
    for name in expected:
        rel="Data/"+name
        need((rel in items)==(name not in {"Map4066.rxdata","Map4067.rxdata"}),"Unexpected shared data collision")
        items[rel]=(seam/name).read_bytes()
    plaza=work/"striaton/overlay"
    art={f"Graphics/Tilesets/UnovaApprovedGeometry{i}.png" for i in (4066,4067)} | {
        f"Graphics/Pictures/UnovaGeometry{i}QA/{j:03}.png" for i,count in ((4066,10),(4067,4))
        for j in range(count)}
    need({f.relative_to(plaza).as_posix() for f in (plaza/"Graphics").rglob("*") if f.is_file()}==art,
         "Unexpected Striaton art inventory")
    need(not art.intersection(items),"Striaton art would replace another map")
    items.update({name:(plaza/name).read_bytes() for name in art})
    return items


def run(stock,mesa,receipt,archive, build_main=main_code, verify=None):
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
    work=runner/"blue-unova-r2-striaton-work"
    bind(stock,work,archive)
    road=work/"route/road"
    base=road/"route-baseline/pilot/Graphics/Tilesets"/(native.NAME+".png")
    graphic=stock/"Graphics/Tilesets"/base.name
    need(not graphic.exists(),"Would overwrite donor pilot atlas")
    shutil.copyfile(base,graphic)
    installed={}
    for rel,raw in payload(work).items():
        out=stock/rel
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
    profile=runner/"blue-unova-r2-striaton-profile"
    profile.mkdir()
    for n in ("appdata","localappdata","saves"): (profile/n).mkdir()
    script=stock/"Data/Scripts.rxdata"
    script.write_bytes(native.patch(script.read_bytes(),build_main(work)))
    nonce=secrets.token_hex(12)
    env={k:v for k,v in os.environ.items() if not any(x in k.upper() for x in ("TOKEN","SECRET"))}
    env.update(BLUE_MAPID_PROFILE=str(profile),BLUE_MAPID_NONCE=nonce,APPDATA=str(profile/"appdata"),
               LOCALAPPDATA=str(profile/"localappdata"),USERPROFILE=str(profile),GALLIUM_DRIVER="llvmpipe",ALSOFT_DRIVERS="null")
    logpath=profile/"native.log"
    try:
        with logpath.open("xb") as log:
            rc=subprocess.run([str(stock/"Game.exe")],cwd=stock,env=env,stdin=subprocess.DEVNULL,
                              stdout=log,stderr=subprocess.STDOUT,timeout=480 if verify else 300).returncode
    except subprocess.TimeoutExpired as exc:
        trace=profile/"stage.txt"
        phase=trace.read_text("utf-8",errors="replace")[-4000:] if trace.is_file() else "before proof bootstrap"
        output=logpath.read_text("utf-8",errors="replace")[-4000:]
        raise RuntimeError("Native runner exceeded time at: "+phase+"\n"+output) from exc
    witness=profile/"proof.txt"
    if rc!=0 or not witness.is_file():
        stage=profile/"stage.txt"
        error=profile/"error.txt"
        details=[x.read_text("utf-8",errors="replace")[-4000:] for x in (stage,error,logpath) if x.is_file()]
        raise RuntimeError("Route 2/Striaton Windows QA failed: "+str(rc)+"\n"+"\n".join(details))
    values=witness.read_text(encoding="utf-8").splitlines()
    if verify:
        result=verify(values,nonce)
    else:
        crosses=("4047,4066,53,25,","4066,4067,8,30,","4067,4066,54,11,","4066,4047,51,1,")
        need(len(values)==8 and values[:4]==[nonce,MARKER,"deny:4","4066,53,25"] and
             all(row.startswith(prefix) and int(row.split(",")[-1])>0
                 for row,prefix in zip(values[4:],crosses)),"Incomplete native seam proof")
        result={"marker":MARKER,"verified_denials":4,"native":values[3:],
                "antecedent_victories_seeded":True,"campaign_changed":False,"user_saves_used":False}
    need(all(sha256(p.read_bytes()).hexdigest()==v for p,v in original.items()) and
         all((stock/rel).read_bytes()==raw for rel,raw in installed.items()),"Stock or candidate inputs changed")
    receipt.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(result["marker"])


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--probe-preflight",type=Path)
    for n in ("stock","archive","mesa","receipt"): p.add_argument("--"+n,type=Path)
    a=p.parse_args()
    if a.probe_preflight:
        work=a.probe_preflight
        payload(work)
        target=work/"route2-striaton-native-main.rb"
        target.write_bytes(main_code(work))
        subprocess.run(["ruby","-c",str(target)],check=True)
    else:
        need(all((a.stock,a.mesa,a.receipt,a.archive)),"Incomplete Windows QA paths")
        run(a.stock,a.mesa,a.receipt,a.archive)
