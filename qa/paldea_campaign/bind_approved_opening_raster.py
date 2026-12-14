"""Bind checked raster pages and geometry in a disposable overlay, never installed."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess

from PIL import Image
from mount_approved_cabo_poco_path import SPECS, loads
from stage_approved_opening_art import child, require

HERE=Path(__file__).parent
IDENTS={8000,8027,8028}

def bind(geometry,art,out):
    geometry,art=geometry.resolve(strict=True),art.resolve(strict=True)
    adv=json.loads(child(art,"receipt.json").read_bytes())
    home=json.loads(child(geometry,"receipt.json").read_bytes())
    require(home["mapid"]==8027 and len(home["sectors"])==2 and home["portals"]==home["events"]==0,
            "Wrong two-floor candidate")
    plan={}
    for ident in sorted(IDENTS):
        raw=child(geometry,f"Data/Map{ident}.rxdata").read_bytes()
        m=loads(raw).attrs
        require(not m["@events"] and not m["@encounter_list"],"Sealed raster would expose a story event")
        if ident==8027:
            meta=home
            src=geometry/"raster"/str(ident)
        else:
            meta,=[row for row in adv["opening_assets"] if row["mapid_reference"]==ident and row["sector"]=="main"]
            wanted,=[s for s in SPECS if s[0]==ident]
            require(meta["source_sha256"]==wanted[4],"Raster mapped from a different approval")
            src=art/"raster"/f"{ident}-main"
        w,h=meta["grid"]
        require([w,h]==[m["@width"],m["@height"]],"Raster and compiled geometry grids disagree")
        boxes=[(x,y,min(x+512,w*32),min(y+512,h*32))
               for y in range(0,h*32,512) for x in range(0,w*32,512)]
        require([tuple(v["bounds"]) for v in meta["pages"]]==boxes,"Gapped, overlapping or reordered pages")
        target=out/"Graphics/Pictures"/f"PaldeaApproved{ident}"
        target.mkdir(parents=True)
        for i,(expected,found) in enumerate(zip(boxes,meta["pages"])):
            name=f"{i:03}.png"
            require(found["file"]==name,"Noncanonical input page")
            page=child(src,name)
            content=page.read_bytes()
            require(sha256(content).hexdigest()==found["sha256"],"Raster page changed")
            with Image.open(page) as im:
                l,t,r,b=expected
                require(im.size==(r-l,b-t),"Raster edge page has incorrect size")
            (target/name).write_bytes(content)
        plan[ident]=[w,h,boxes]
    require({p.name for p in (geometry/"Data").iterdir()}==
            {"Tilesets.rxdata","MapInfos.rxdata",*(f"Map{i}.rxdata" for i in IDENTS)},
            "Unexpected shared data or external map")
    shutil.copytree(geometry/"Data",out/"Data")
    shutil.copytree(geometry/"Graphics/Tilesets",out/"Graphics/Tilesets")
    config="BLUE_PALDEA_RASTER_PLAN={"+",\n".join(str(i)+"=>"+json.dumps(row) for i,row in plan.items())+"}.freeze"
    code=(out/"raster.rb")
    code.write_text(config+"\n"+(HERE/"paldea_approved_raster.rb").read_text(encoding="utf-8"),encoding="utf-8")
    subprocess.run(["ruby","-c",str(code)],check=True)
    (out/"binding-receipt.json").write_text(json.dumps({"mapids":sorted(plan),
        "approved_drawings":4,"raster_pages":sum(len(row[2]) for row in plan.values()),
        "portals":0,"gameplay_validated":False,"campaign_changed":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_OPENING_RASTER_BINDING_STATIC_OK",*(sorted(plan)))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("geometry","art","out"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    bind(a.geometry,a.art,a.out)
