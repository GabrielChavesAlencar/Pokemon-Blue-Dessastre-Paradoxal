"""Mount the two approved Paldea home floors on their one reserved QA map.

This is detached geometry only; the staircase and front exit stay closed.
"""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image
from mount_approved_cabo_poco_path import ROOT, table, pack, loads, serialize, RubyObject
from stage_approved_opening_art import require, child

MID=8027
KEY="paldea:sv:player_home"
SLICES=(
    ("upper","interiores/01-cabo-poco-quarto-2f/mapa.png",(22,15),(2,2),
     ((10,16,10,12),),(11,11),(16,12)),
    ("ground","interiores/02-cabo-poco-terreo/mapa.png",(38,17),(28,2),
     ((12,21,13,14),(21,24,13,13)),(22,13),(12,14)),
)

def connected(cells,start):
    queue=[start]
    seen={start}
    for x,y in queue:
        for p in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if p in cells and p not in seen:
                seen.add(p)
                queue.append(p)
    return seen

def compile_home(qa,archive,out):
    qa,archive=qa.resolve(strict=True),archive.resolve(strict=True)
    data=out/"Data"
    data.mkdir(parents=True)
    src=json.loads(child(archive,"index.json").read_bytes())
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    require([k for k,v in reg.items() if v["id"]==MID]==[KEY] and reg[KEY]["owner"]=="paldea"
            and reg[KEY]["state"]=="reserved","Casa perdeu a reserva exclusiva")
    ni,nt=(child(qa,"Data/"+n).read_bytes() for n in ("MapInfos.rxdata","Tilesets.rxdata"))
    oi,ot=loads(ni),loads(nt)
    require(len(oi)==209 and {8000,8028}<=oi.keys() and MID not in oi and
            not (qa/"Data"/f"Map{MID}.rxdata").exists(),"Base precisa ter apenas os dois candidatos do piloto")
    infos,tiles=deepcopy(oi),deepcopy(ot)
    w,h=68,21
    atlas=Image.new("RGBA",(w*32,h*32))
    walk=set()
    rec=[]
    for slug,rel,(sw,sh),(dx,dy),boxes,start,end in SLICES:
        entry,=[m for m in src["maps"] if any(f["file"]==rel for f in m["files"])]
        f,=[f for f in entry["files"] if f["file"]==rel]
        raw=child(archive,rel).read_bytes()
        require(entry["mapid"] is None and entry["integrated"] is False and
                sha256(raw).hexdigest()==f["sha256"] and f["tiles"]==[sw,sh],"Arte aprovada incorreta")
        from io import BytesIO
        with Image.open(BytesIO(raw)) as im:
            picture=im.convert("RGBA")
        require(picture.size==(sw*32,sh*32),"Dimensões do setor mudaram")
        x0,y0=dx*32,dy*32
        area=(x0,y0,x0+picture.width,y0+picture.height)
        atlas.paste(picture,(x0,y0))
        require(atlas.crop(area).tobytes()==picture.tobytes(),"Pixels do andar alterados")
        local={(x,y) for l,r,t,b in boxes for x in range(l,r+1) for y in range(t,b+1)}
        require(start in local and end in local and connected(local,start)==local
                and all(0<x<sw-1 and 0<y<sh-1 for x,y in local),"Faixa interna sem passagem segura")
        def real_floor(c):
            x,y=c
            sample=[picture.getpixel((x*32+a,y*32+b)) for a in (8,16,24) for b in (8,16,24)]
            return sum(A==255 and R>108 and R>G and G>B for R,G,B,A in sample)>=6
        require(all(real_floor(c) for c in local),"Faixa revisada não confere com o piso de madeira")
        cells={(x+dx,y+dy) for x,y in local}
        require(not cells&walk,"Setores sobrepostos")
        walk.update(cells)
        rec.append({"label":slug,"source_sha256":f["sha256"],"bounds_px":area,
                    "spawn":[start[0]+dx,start[1]+dy],"target":[end[0]+dx,end[1]+dy],
                    "dry_cells":len(cells),"stairs_linked":False})
    require(all(len(connected(walk,tuple(r["spawn"])))==r["dry_cells"] for r in rec),
            "Uma escada abriu sem autorização de geometria")
    tile=deepcopy(tiles[1])
    slot=len(tiles)
    label=f"PaldeaApprovedGeometry{MID}"
    tile.attrs.update({"@id":slot,"@name":label.encode(),"@tileset_name":label.encode(),
                       "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b"",
                       "@passages":table([15]*385+[0]),"@priorities":table([0]*386),
                       "@terrain_tags":table([0]*386)})
    tiles.append(tile)
    ground=[385 if (x,y) in walk else 384 for y in range(h) for x in range(w)]
    raw=pack({"width":w,"height":h},slot,[ground,[0]*(w*h),[0]*(w*h)])
    require(not loads(raw).attrs["@events"],"Uma porta ou evento apareceu")
    (data/f"Map{MID}.rxdata").write_bytes(raw)
    infos[MID]=RubyObject("RPG::MapInfo",{"@name":"Casa de Cabo Poco [QA]".encode(),
         "@order":max(v.attrs["@order"] for v in infos.values())+1,
         "@parent_id":0,"@expanded":False,"@scroll_x":0,"@scroll_y":0})
    for name,rows in (("MapInfos.rxdata",infos),("Tilesets.rxdata",tiles)):
        blob=serialize(rows)
        require(loads(blob)==rows,"Registro compartilhado não sobreviveu à montagem")
        (data/name).write_bytes(blob)
    require({k:v for k,v in infos.items() if k!=MID}==oi and tiles[:-1]==ot,"Arquivo compartilhado mudou")
    for mid in (8000,8028):
        filename=f"Map{mid}.rxdata"
        (data/filename).write_bytes(child(qa,"Data/"+filename).read_bytes())
    graphics=out/"Graphics/Tilesets"
    graphics.mkdir(parents=True)
    for mid in (8000,8028):
        n=f"PaldeaApprovedGeometry{mid}.png"
        (graphics/n).write_bytes(child(qa,"Graphics/Tilesets/"+n).read_bytes())
    Image.new("RGBA",(256,32)).save(graphics/(label+".png"))
    save=out/"raster"/str(MID)
    save.mkdir(parents=True)
    pages=[]
    replay=Image.new("RGBA",atlas.size)
    for y in range(0,atlas.height,512):
        for x in range(0,atlas.width,512):
            box=(x,y,min(x+512,atlas.width),min(y+512,atlas.height))
            filename=f"{len(pages):03d}.png"
            atlas.crop(box).save(save/filename)
            with Image.open(save/filename) as page:
                replay.paste(page,(x,y))
            pages.append({"file":filename,"bounds":box,"sha256":sha256((save/filename).read_bytes()).hexdigest()})
    require(replay.tobytes()==atlas.tobytes(),"Segmentação alterou os pixels")
    (out/"receipt.json").write_text(json.dumps({"mapid":MID,"grid":[w,h],"sectors":rec,
        "pages":pages,"new_ids":0,"portals":0,"events":0,"gameplay_validated":False,
        "release":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_HOME_TWO_DRY_FLOORS_STATIC_OK",MID,*(r["dry_cells"] for r in rec))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("qa","archive","out"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    compile_home(a.qa,a.archive,a.out)
