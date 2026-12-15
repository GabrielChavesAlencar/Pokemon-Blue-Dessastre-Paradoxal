"""Mount independently reviewed early Treasure Hunt corridors without opening travel."""
import argparse
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import shutil
import subprocess

from PIL import Image
from mount_approved_cabo_poco_path import ROOT, table, pack, loads, serialize, RubyObject
from mount_approved_player_home import connected
from stage_approved_opening_art import child, require

SPECS=(
 (8003,"cortondo","Cortondo","04-cortondo",(69,50),(21,34,33,48),
    {(196,175,135),(141,124,93)},(31,34),(22,48),48),
 (8013,"province_02","Província Sul 2","14-paldea-south-area-2",(69,52),(26,48,29,36),
    {(198,171,114),(145,125,88),(181,155,104)},(32,31),(47,36),30),
 (8014,"province_03","Província Sul 3","15-paldea-south-area-3",(68,48),(2,13,24,27),
    {(203,176,132),(145,125,88),(181,155,104)},(6,26),(13,26),12),
)

def pages(im,directory):
    directory.mkdir()
    combined=Image.new("RGBA",im.size)
    boxes=[]
    for y in range(0,im.height,512):
        for x in range(0,im.width,512):
            box=(x,y,min(x+512,im.width),min(y+512,im.height))
            part=directory/f"{len(boxes):03}.png"
            im.crop(box).save(part)
            with Image.open(part) as src:
                combined.paste(src,box)
            boxes.append(box)
    require(combined.tobytes()==im.tobytes(),"Approved raster pixels changed")
    return boxes

def mount(base,archive,out):
    base,archive=base.resolve(strict=True),archive.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Expected a separate QA fixture")
    ledge=json.loads(child(base,"upper-ledge-receipt.json").read_bytes())
    require(not ledge["campaign_installed"] and not ledge["engine_tested"],"Unexpected previously published build")
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    index=json.loads(child(archive,"index.json").read_bytes())["maps"]
    slots=("Data/MapInfos.rxdata","Data/Tilesets.rxdata")
    orig_info,orig_tiles=(loads(child(base,f).read_bytes()) for f in slots)
    infos,tiles=deepcopy(orig_info),deepcopy(orig_tiles)
    mids={r[0] for r in SPECS}
    require(not (mids & infos.keys()),"A campaign MapID is already in use")
    raster=child(base,"raster.rb").read_text(encoding="utf-8")
    cfg,sep,body=raster.partition("}.freeze\n")
    require(bool(sep) and cfg.startswith("BLUE_PALDEA_RASTER_PLAN={") and
                         "module PaldeaApprovedRasterQA" in body,"Approved raster plan not available")
    shutil.copytree(base,out)
    rows=[]
    for mid,owner,title,folder,(w,h),(x0,x1,y0,y1),palette,first,last,expected in SPECS:
        key="paldea:sv:"+owner
        require([k for k,v in reg.items() if v["id"]==mid]==[key] and reg[key]["owner"]=="paldea"
                and reg[key]["state"]=="reserved" and f"{mid}=>" not in cfg,"Central owner not proven: "+key)
        case=f"exteriores/{folder}/mapa.png"
        source,=[s for s in index if any(v["file"]==case for v in s["files"])]
        meta,=[v for v in source["files"] if v["file"]==case]
        original=child(archive,case).read_bytes()
        require(source["status"]=="aprovado-visual" and not source["integrated"] and source["mapid"] is None
                and meta["tiles"]==[w,h] and sha256(original).hexdigest()==meta["sha256"],"Approved art mismatch")
        with Image.open(BytesIO(original)) as im:
            require(im.size==(w*32,h*32),"Grid changed")
            art=im.convert("RGBA")
        # Use only sampled road pixels inside the approved strip. Other surfaces
        # stay closed until walking and event ownership can be given witnesses.
        colors={(*rgb,255) for rgb in palette}
        candidate={(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)
             if sum(art.getpixel((x*32+i,y*32+j)) in colors
                    for i in range(6,27,4) for j in range(6,27,4))>=22}
        require(first in candidate,"Dry entry carries no path")
        mask=connected(candidate,first)
        require(len(mask)==expected and last in mask and all(0<x<w-1 and 0<y<h-1 for x,y in mask),
                "Mask took an unreviewed route or opened the edge")
        label=f"PaldeaApprovedGeometry{mid}"
        slot=len(tiles)
        t=deepcopy(tiles[1])
        t.attrs.update({"@id":slot,"@name":label.encode(),"@tileset_name":label.encode(),
            "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b"",
            "@passages":table([15]*385+[0]),"@priorities":table([0]*386),"@terrain_tags":table([0]*386)})
        tiles.append(t)
        ground=[385 if (x,y) in mask else 384 for y in range(h) for x in range(w)]
        built=pack({"width":w,"height":h},slot,[ground,[0]*(w*h),[0]*(w*h)])
        row=loads(built).attrs
        require(not row["@events"] and not row["@encounter_list"],"A dry mount escaped isolation")
        target=out/"Data"/f"Map{mid}.rxdata"
        require(not target.exists(),"Existing map path collision")
        target.write_bytes(built)
        infos[mid]=RubyObject("RPG::MapInfo",{"@name":(title+" [QA]").encode(),
            "@order":max(m.attrs["@order"] for m in infos.values())+1,"@parent_id":0,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        target=out/"Graphics"/"Tilesets"/(label+".png")
        require(not target.exists(),"Existing geometry graphic collision")
        Image.new("RGBA",(256,32)).save(target)
        boxes=pages(art,out/"Graphics"/"Pictures"/f"PaldeaApproved{mid}")
        cfg+=f",\n{mid}=>"+json.dumps([w,h,boxes])
        rows.append({"mapid":mid,"entry":[*first],"witness":[*last],"dry_cells":len(mask),
                     "source_sha256":meta["sha256"],"raster_exact":True,"portal_open":False})
    require({k:v for k,v in infos.items() if k not in mids}==orig_info and tiles[:len(orig_tiles)]==orig_tiles,
            "Existing maps or tilesets were replaced")
    for f,value in zip(slots,(infos,tiles)):
        payload=serialize(value)
        require(loads(payload)==value,"Shared file does not round-trip")
        (out/f).write_bytes(payload)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if "Data/"+f.name not in slots),"An unrelated map or compilation changed")
    script=out/"raster.rb"
    script.write_text(cfg+sep+body,encoding="utf-8")
    subprocess.run(["ruby","-c",str(script)],check=True)
    (out/"treasure-south-receipt.json").write_text(json.dumps({
        "maps":rows,"new_ids":0,"ports":0,"engine_tested":False,"campaign_installed":False
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_TREASURE_SOUTH_RASTER_DRY_OK",*(f"{r['mapid']}:{r['dry_cells']}" for r in rows))

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        a.add_argument("--"+key,type=Path,required=True)
    x=a.parse_args()
    mount(x.base,x.archive,x.out)
