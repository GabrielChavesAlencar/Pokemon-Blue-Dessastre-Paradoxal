"""Compile four more approved Paldea dry corridors without creating a portal."""
import argparse
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from PIL import Image
from mount_approved_cabo_poco_path import ROOT, table, pack, loads, serialize, RubyObject
from mount_approved_player_home import connected
from stage_approved_opening_art import child, require

CIVIC={(201,173,129),(226,214,178)}
LOBBY={(173,130,103),(110,121,136),(214,156,108),(136,111,103),(210,174,125)}
SOUTH={(198,171,114),(181,155,104),(145,125,88)}
SPECS=(
    (8012,"province_01","Província Sul 1","exteriores/13-paldea-south-area-1/mapa.png",
        (81,52),((27,35,28,47),),SOUTH,21,(32,47),(34,28),33),
    (8001,"los_platos","Los Platos","exteriores/02-losplatos/mapa.png",
        (50,38),((21,27,1,19),(24,42,18,36)),CIVIC,24,(24,1),(23,17),37),
    (8002,"mesagoza","Mesagoza","exteriores/03-mesagoza/mapa.png",
        (100,89),((48,51,60,87),),CIVIC,24,(49,87),(49,60),69),
    (8031,"academy","Academia de Mesagoza","interiores/03-academia-saguao-biblioteca/mapa.png",
        (40,22),((11,28,11,19),),LOBBY,24,(20,19),(16,11),162),
)
BASE={8000,8027,8028}

def prepare(qa,archive,out):
    qa,archive=qa.resolve(strict=True),archive.resolve(strict=True)
    idx=json.loads(child(archive,"index.json").read_bytes())
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    ni,nt=(child(qa,"Data/"+f).read_bytes() for f in ("MapInfos.rxdata","Tilesets.rxdata"))
    oi,ot=loads(ni),loads(nt)
    new={x[0] for x in SPECS}
    require(len(oi)==210 and BASE<=oi.keys() and not new&oi.keys(),"Existing QA inventory changed")
    infos,tiles=deepcopy(oi),deepcopy(ot)
    data,graphics=out/"Data",out/"Graphics/Tilesets"
    data.mkdir(parents=True)
    graphics.mkdir(parents=True)
    for mid in BASE:
        n=f"Map{mid}.rxdata"
        (data/n).write_bytes(child(qa,"Data/"+n).read_bytes())
        n=f"PaldeaApprovedGeometry{mid}.png"
        (graphics/n).write_bytes(child(qa,"Graphics/Tilesets/"+n).read_bytes())
    rec=[]
    for mid,owner,title,rel,(w,h),boxes,colors,minimum,spawn,target,expected in SPECS:
        key="paldea:sv:"+owner
        require([k for k,v in reg.items() if v["id"]==mid]==[key] and reg[key]["owner"]=="paldea"
                and reg[key]["state"]=="reserved","Central owner not proven: "+title)
        row,=[m for m in idx["maps"] if any(f["file"]==rel for f in m["files"])]
        f,=[f for f in row["files"] if f["file"]==rel]
        art=child(archive,rel).read_bytes()
        require(row["status"]=="aprovado-visual" and row["mapid"] is None and not row["integrated"]
                and sha256(art).hexdigest()==f["sha256"] and f["tiles"]==[w,h],"Wrong approval: "+title)
        with Image.open(BytesIO(art)) as source:
            require(source.size==(w*32,h*32),"Wrong approved size: "+title)
            im=source.convert("RGB")
        band={(x,y) for l,r,t,b in boxes for x in range(l,r+1) for y in range(t,b+1)}
        candidates={(x,y) for x,y in band if sum(im.getpixel((x*32+a,y*32+b)) in colors
            for a in range(6,27,4) for b in range(6,27,4))>=minimum}
        require(spawn in candidates,"Arrival obstructed in "+title)
        cells=connected(candidates,spawn)
        require(len(cells)==expected and target in cells and all(0<x<w-1 and 0<y<h-1 for x,y in cells),
            "Dry route or retained boundaries changed in "+title)
        label=f"PaldeaApprovedGeometry{mid}"
        tile=deepcopy(tiles[1])
        slot=len(tiles)
        tile.attrs.update({"@id":slot,"@name":label.encode(),"@tileset_name":label.encode(),
            "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b"",
            "@passages":table([15]*385+[0]),"@priorities":table([0]*386),"@terrain_tags":table([0]*386)})
        tiles.append(tile)
        ground=[385 if (x,y) in cells else 384 for y in range(h) for x in range(w)]
        built=pack({"width":w,"height":h},slot,[ground,[0]*(w*h),[0]*(w*h)])
        m=loads(built).attrs
        require(not m["@events"] and not m["@encounter_list"],"New events or encounters escaped isolation")
        (data/f"Map{mid}.rxdata").write_bytes(built)
        infos[mid]=RubyObject("RPG::MapInfo",{"@name":(title+" [QA]").encode(),
            "@order":max(m.attrs["@order"] for m in infos.values())+1,"@parent_id":0,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        Image.new("RGBA",(256,32)).save(graphics/(label+".png"))
        rec.append({"mapid":mid,"source_sha256":f["sha256"],"map_sha256":sha256(built).hexdigest(),
                    "grid":[w,h],"spawn":spawn,"target":target,"dry_cells":len(cells), "unconnected":True})
    require({k:v for k,v in infos.items() if k not in new}==oi and tiles[:len(ot)]==ot,
            "Existing regions or shared tiles changed")
    for n,v in (("MapInfos.rxdata",infos),("Tilesets.rxdata",tiles)):
        raw=serialize(v)
        require(loads(raw)==v,"Shared data failed round-trip")
        (data/n).write_bytes(raw)
    (out/"receipt.json").write_text(json.dumps({"changed_mapids":sorted(new),"maps":rec,
        "new_ids":0,"portal_events":0,"raster_and_campaign_tested":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_SOUTH_CAPITAL_DRY_STATIC_OK",*(f"{r['mapid']}:{r['dry_cells']}" for r in rec))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("qa","archive","out"):
        p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    prepare(a.qa,a.archive,a.out)
