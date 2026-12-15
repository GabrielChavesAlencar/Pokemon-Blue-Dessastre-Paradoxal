"""Mount only the reviewed dry entry corridor of the approved Inlet Grotto."""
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

MID=8029
OWNER="paldea:sv:inlet_grotto"
ART="cavernas/a01-inlet-grotto/mapa.png"
DIGEST="854dec971530ba71f42fdab39d9d62cdb1ea22b1245eb9a16b6bf011abde683b"
GRID=(48,54)
SPAWN=(31,52)
DRY_WITNESS=(31,40)
MOUTH_CAP=(31,53)
BASE={8000,8001,8002,8012,8027,8028,8031}
REVIEWED={(x,y) for x in range(30,33) for y in range(40,53)}

def prepare(base,archive,out):
    base,archive=base.resolve(strict=True),archive.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),
            "New cave candidate requires fresh output outside old QA")
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require([k for k,v in reg.items() if v["id"]==MID]==[OWNER] and reg[OWNER]["owner"]=="paldea"
            and reg[OWNER]["state"]=="reserved","Cave does not own the central MapID")
    sealed=json.loads(child(base,"binding-receipt.json").read_bytes())
    require(set(sealed["mapids"])==BASE and not sealed["portals"] and not sealed["campaign_changed"],
            "Expected the sealed opening QA base")
    index=json.loads(child(archive,"index.json").read_bytes())
    m,=[r for r in index["maps"] if any(f["file"]==ART for f in r["files"])]
    f,=[f for f in m["files"] if f["file"]==ART]
    raw=child(archive,ART).read_bytes()
    require(m["status"]=="aprovado-visual" and not m["integrated"] and m["mapid"] is None
            and sha256(raw).hexdigest()==f["sha256"]==DIGEST and tuple(f["tiles"])==GRID,
            "Approved cave bytes or grid changed")
    w,h=GRID
    with Image.open(BytesIO(raw)) as src:
        im=src.convert("RGBA")
    require(im.size==(w*32,h*32),"Wrong cape or cave art dimensions")
    def dry(c):
        x,y=c
        samples=(im.getpixel((x*32+a,y*32+b)) for a in range(6,27,4) for b in range(6,27,4))
        return sum(A==255 and 68<=R<=210 and 1<=R-G<=55 and 2<=G-B<=45 for R,G,B,A in samples)==36
    require(len(REVIEWED)==39 and all(dry(c) for c in REVIEWED) and
            DRY_WITNESS in connected(REVIEWED,SPAWN)==REVIEWED and MOUTH_CAP not in REVIEWED and
            all(0<x<w-1 and 0<y<h-1 for x,y in REVIEWED),"Cave floor or retained cap failed review")
    paths=("Data/MapInfos.rxdata","Data/Tilesets.rxdata")
    oi,ot=(loads(child(base,p).read_bytes()) for p in paths)
    filename=f"Data/Map{MID}.rxdata"
    require(MID not in oi and not (base/filename).exists() and BASE<=set(oi),
            "Cave MapID is busy, or older maps were lost")
    infos,tiles=deepcopy(oi),deepcopy(ot)
    slot=len(tiles)
    label=f"PaldeaApprovedGeometry{MID}"
    t=deepcopy(tiles[1])
    t.attrs.update({"@id":slot,"@name":label.encode(),"@tileset_name":label.encode(),
                    "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b"",
                    "@passages":table([15]*385+[0]),"@priorities":table([0]*386),"@terrain_tags":table([0]*386)})
    tiles.append(t)
    bottom=[385 if (x,y) in REVIEWED else 384 for y in range(h) for x in range(w)]
    r=pack({"width":w,"height":h},slot,[bottom,[0]*(w*h),[0]*(w*h)])
    n=loads(r).attrs
    require(not n["@events"] and not n["@encounter_list"] and n["@tileset_id"]==slot,"Undeclared cave gameplay")
    infos[MID]=RubyObject("RPG::MapInfo",{"@name":b"Inlet Grotto [QA]",
        "@order":max(v.attrs["@order"] for v in oi.values())+1,"@parent_id":0,
        "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    require({k:v for k,v in infos.items() if k!=MID}==oi and tiles[:-1]==ot,"Prior MapInfo or tileset was changed")
    shutil.copytree(base,out)
    for p,V in zip(paths,(infos,tiles)):
        encoded=serialize(V)
        require(loads(encoded)==V,"Shared map table did not round-trip")
        (out/p).write_bytes(encoded)
    (out/filename).write_bytes(r)
    Image.new("RGBA",(256,32)).save(out/"Graphics/Tilesets"/(label+".png"))
    dest=out/"Graphics/Pictures"/f"PaldeaApproved{MID}"
    dest.mkdir()
    boxes=[]
    replay=Image.new("RGBA",im.size)
    for y in range(0,im.height,512):
        for x in range(0,im.width,512):
            box=(x,y,min(x+512,im.width),min(y+512,im.height))
            f=dest/f"{len(boxes):03}.png"
            im.crop(box).save(f)
            with Image.open(f) as page:
                replay.paste(page,(x,y))
            boxes.append(box)
    require(im.tobytes()==replay.tobytes(),"Cave art changed in raster split")
    render=child(base,"raster.rb").read_text(encoding="utf-8")
    config,sep,body=render.partition("}.freeze\n")
    require(bool(sep) and config.startswith("BLUE_PALDEA_RASTER_PLAN={")
            and f"{MID}=>" not in config and "module PaldeaApprovedRasterQA" in body,
            "Cannot safely extend the bound raster plan")
    (out/"raster.rb").write_text(config+f",\n{MID}=>"+json.dumps([w,h,boxes])+sep+body,encoding="utf-8")
    subprocess.run(["ruby","-c",str(out/"raster.rb")],check=True)
    for i in BASE:
        p=f"Data/Map{i}.rxdata"
        require(child(base,p).read_bytes()==(out/p).read_bytes(),"An existing map was altered")
    (out/"inlet-grotto-receipt.json").write_text(json.dumps({
        "mapid":MID,"owner":OWNER,"source_sha256":DIGEST,"map_sha256":sha256(r).hexdigest(),
        "grid":GRID,"dry_spawn":SPAWN,"dry_witness":DRY_WITNESS,"dry_cells":len(REVIEWED),
        "sealed_mouth_cap":MOUTH_CAP,"external_transfers":0,"events":0,"new_mapids":0,
        "engine_tested":False,"campaign_activated":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_INLET_GROTTO_DRY_RASTER_STATIC_OK",MID,len(REVIEWED),len(boxes))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    v=p.parse_args()
    prepare(v.base,v.archive,v.out)
