"""Compile the approved Cabo Poco and Poco Path into detached RGSS geometry."""
import argparse
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import struct
import sys

from PIL import Image
from stage_approved_opening_art import require, child

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/"qa/mapid_lab"))
from paldea_cabo_poco import pack, loads, serialize, RubyData, RubyObject, obj

SPECS=(
    (8000,"cabo_poco","Cabo Poco","exteriores/01-cabo-poco/mapa.png",
     "e314c638775832f44421e4671fda02514e93f104a1484cb17692c88deb8bd0f7",
     (72,36),(32,1),(34,10),42),
    (8028,"poco_path","Poco Path","exteriores/32-poco-path/mapa.png",
     "d34001a8594e4a44d5983f53e33d2feee33b5ef2283d2c2e07ea99e411c54d7d",
     (52,67),(23,65),(22,11),268),
)
CABO={(214,174,115),(217,182,123),(222,184,125),(228,195,140),(236,209,160),(234,219,174)}
POCO={(195,161,115),(191,159,115),(163,136,99),(155,131,93)}

def table(values):
    return RubyData("Table",struct.pack("<5I",1,len(values),1,1,len(values))
                    +struct.pack(f"<{len(values)}H",*values))

def mask(im,mid,spawn,end,expected):
    # Read 36 samples from the middle of each tile, inside the hand-reviewed bands.
    # Only the connected core of the dirt road is allowed; no grass, beach or cliffs.
    if mid==8000:
        band={(x,y) for y in range(1,18) for x in range(10,38) if x>=30 or y>=12}
        palette,count=CABO,19
    else:
        band={(x,y) for y in range(11,66) for x in range(19,33)}
        palette,count=POCO,24
    cells={(x,y) for x,y in band if sum(im.getpixel((x*32+a,y*32+b)) in palette
           for a in range(6,27,4) for b in range(6,27,4))>=count}
    require(spawn in cells,"Pilot arrival obstructed")
    reachable={spawn}
    pending=[spawn]
    for x,y in pending:
        for p in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if p in cells and p not in reachable:
                reachable.add(p)
                pending.append(p)
    require(len(reachable)==expected and end in reachable,"Reviewed dry corridor changed")
    return reachable

def compile_pilot(stock,archive,out):
    stock,archive=stock.resolve(strict=True),archive.resolve(strict=True)
    data=out/"Data"
    data.mkdir(parents=True)
    ni,nt=(child(stock,"Data/"+n).read_bytes() for n in ("MapInfos.rxdata","Tilesets.rxdata"))
    old_i,old_t=loads(ni),loads(nt)
    require(isinstance(old_i,dict) and isinstance(old_t,list) and len(old_i)==207,
            "Not the pinned disposable donor")
    infos,tiles=deepcopy(old_i),deepcopy(old_t)
    reg=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    report=[]
    for mid,key,title,rel,digest,(w,h),spawn,end,expected in SPECS:
        key="paldea:sv:"+key
        require([k for k,v in reg.items() if v["id"]==mid]==[key] and reg[key]["owner"]=="paldea"
                and reg[key]["state"]=="reserved","MapID ownership changed")
        name=f"Map{mid}.rxdata"
        require(mid not in infos and not (stock/"Data"/name).exists(),"Physical or indexed MapID is occupied")
        p=child(archive,rel)
        require(sha256(p.read_bytes()).hexdigest()==digest,"Wrong approved art")
        with Image.open(p) as source:
            im=source.convert("RGB")
        require(im.size==(w*32,h*32),"Artwork grid changed")
        walk=mask(im,mid,spawn,end,expected)
        require(all(0<x<w-1 and 0<y<h-1 for x,y in walk),"Exterior boundary opened")
        label=f"PaldeaApprovedGeometry{mid}"
        t=deepcopy(tiles[1])
        slot=len(tiles)
        t.attrs.update({"@id":slot,"@name":label.encode(),"@tileset_name":label.encode(),
                        "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b"",
                        "@passages":table([15]*385+[0]),"@priorities":table([0]*386),
                        "@terrain_tags":table([0]*386)})
        tiles.append(t)
        ground=[385 if (x,y) in walk else 384 for y in range(h) for x in range(w)]
        raw=pack({"width":w,"height":h},slot,[ground,[0]*(w*h),[0]*(w*h)])
        m=obj(loads(raw),"RPG::Map")
        require(not m["@events"] and not m["@encounter_list"] and m["@tileset_id"]==slot,
                "Unexpected plot event or encounter")
        (data/name).write_bytes(raw)
        infos[mid]=RubyObject("RPG::MapInfo",{"@name":(title+" [QA]").encode(),
            "@order":max(v.attrs["@order"] for v in infos.values())+1,"@parent_id":0,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        # Transparent collision sheet; the approved raster is attached separately.
        dest=out/"Graphics/Tilesets"
        dest.mkdir(parents=True,exist_ok=True)
        Image.new("RGBA",(256,32)).save(dest/(label+".png"))
        report.append({"mapid":mid,"grid":[w,h],"walk_cells":len(walk),"spawn":spawn,"dry_target":end,
                       "image_sha256":digest,"map_sha256":sha256(raw).hexdigest(),
                       "portals":0,"events":0,"encounters":0})
    require({k:v for k,v in infos.items() if k in old_i}==old_i and tiles[:len(old_t)]==old_t,
            "Other map or tileset modified")
    for filename,n in (("MapInfos.rxdata",infos),("Tilesets.rxdata",tiles)):
        s=serialize(n)
        require(loads(s)==n,"Shared table failed round trip")
        (data/filename).write_bytes(s)
    (out/"receipt.json").write_text(json.dumps({"maps":report,"new_ids":0,"raster_linked_in_engine":False,
        "gameplay_validated":False,"base_or_campaign_changed":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_OPENING_DRY_GEOMETRY_STATIC_OK",*(x["mapid"] for x in report))

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    for n in ("stock","archive","out"):
        a.add_argument("--"+n,type=Path,required=True)
    v=a.parse_args()
    compile_pilot(v.stock,v.archive,v.out)
