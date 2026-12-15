"""Bind checked raster pages and geometry in a disposable overlay, never installed."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from io import BytesIO
import shutil
import subprocess

from PIL import Image
from mount_approved_cabo_poco_path import SPECS, loads
from stage_approved_opening_art import child, require
from mount_approved_south_capital import SPECS as SOUTH
from mount_approved_player_home import MID as HOME_ID

HERE=Path(__file__).parent
IDENTS={8000,8027,8028,*(row[0] for row in SOUTH)}

def compile_exact_pages(archive, geom, mid, out):
    row=next(s for s in SOUTH if s[0]==mid)
    rel=row[3]
    record,=[r for r in geom["maps"] if r["mapid"]==mid]
    raw=child(archive,rel).read_bytes()
    require(sha256(raw).hexdigest()==record["source_sha256"] and record["unconnected"],
            "Geometry was built from a different approved drawing")
    with Image.open(BytesIO(raw)) as source:
        image=source.convert("RGBA")
    w,h=record["grid"]
    require(image.size==(w*32,h*32),"Approved art dimensions changed")
    dest=out/"pages"/str(mid)
    dest.mkdir(parents=True)
    replay=Image.new("RGBA",image.size)
    pages=[]
    for y in range(0, image.height, 512):
        for x in range(0, image.width, 512):
            box=(x,y,min(x+512,image.width),min(y+512,image.height))
            filename=f"{len(pages):03}.png"
            path=dest/filename
            image.crop(box).save(path)
            with Image.open(path) as decoded:
                replay.paste(decoded,(x,y))
            pages.append({"file":filename,"bounds":box,"sha256":sha256(path.read_bytes()).hexdigest()})
    require(replay.tobytes()==image.tobytes(),"Approved art was resampled or altered")
    return {"grid":(w,h),"pages":pages},dest

def bind(geometry,art,home_geometry,archive,out):
    geometry,art=geometry.resolve(strict=True),art.resolve(strict=True)
    adv=json.loads(child(art,"receipt.json").read_bytes())
    out=out.resolve()
    home_geometry,archive=(x.resolve(strict=True) for x in (home_geometry,archive))
    require(not out.exists() and not out.is_relative_to(geometry),"Need a fresh render candidate")
    south=json.loads(child(geometry,"receipt.json").read_bytes())
    home=json.loads(child(home_geometry,"receipt.json").read_bytes())
    require(set(south["changed_mapids"])=={x[0] for x in SOUTH} and south["portal_events"]==0,
            "Requires the sealed campaign sample, not a released build")
    require(home["mapid"]==8027 and len(home["sectors"])==2 and home["portals"]==home["events"]==0,
            "Wrong two-floor candidate")
    plan={}
    for ident in sorted(IDENTS):
        raw=child(geometry,f"Data/Map{ident}.rxdata").read_bytes()
        m=loads(raw).attrs
        require(not m["@events"] and not m["@encounter_list"],"Sealed raster would expose a story event")
        if ident==HOME_ID:
            meta=home
            src=home_geometry/"raster"/str(ident)
        elif ident in set(south["changed_mapids"]):
            require(sha256(raw).hexdigest()==next(r["map_sha256"] for r in south["maps"] if r["mapid"]==ident),
                    "Southern map bytes changed after preflight")
            meta,src=compile_exact_pages(archive,south,ident,out)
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
        "approved_drawings":8,"raster_pages":sum(len(row[2]) for row in plan.values()),
        "portals":0,"gameplay_validated":False,"campaign_changed":False},indent=2)+"\n",encoding="utf-8")
    shutil.rmtree(out/"pages")
    print("PALDEA_APPROVED_SOUTH_CAPITAL_RASTER_STATIC_OK",*(sorted(plan)))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("geometry","art","home_geometry","archive","out"):
        p.add_argument("--"+n.replace("_","-"),type=Path,required=True)
    a=p.parse_args()
    bind(a.geometry,a.art,a.home_geometry,a.archive,a.out)
