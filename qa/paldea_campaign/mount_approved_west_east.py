"""Stage approved Porto Marinada, Zapapico, and Asado dry corridors with access sealed."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess

from PIL import Image
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT,table,pack,loads,serialize,RubyObject
from mount_approved_gym_towns import crop,reviewed
from mount_approved_treasure_south import pages
from stage_approved_opening_art import child,require

SITES=[
    (8007,"porto_marinada","Porto Marinada","exteriores/08-portomarinada/mapa.png",
     ((34,50,18,36),{(206,220,206),(200,212,194),(117,136,132),(225,232,230)},27,(35,22),(45,34),116)),
    (8008,"zapapico","Zapapico","exteriores/11-zapapico/mapa.png",
     ((4,23,20,24),{(189,204,194),(126,143,137),(226,214,178),(186,201,189),(197,209,208)},27,(4,21),(15,21),36)),
    (8034,"asado_desert","Deserto Asado","exteriores/34-deserto-asado/mapa.png",
     ((56,79,28,35),{(212,181,132),(208,174,119)},27,(56,28),(71,30),61)),
]

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    lead=json.loads(child(base,"cortondo-olive-court-receipt.json").read_bytes())
    require(lead["mapid"]==8003 and not lead["door_open"] and not lead["campaign_installed"],
            "Expected earlier sealed cohorts preserved")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    ip,tp="Data/MapInfos.rxdata","Data/Tilesets.rxdata"
    i0,t0=map(lambda n: loads(child(base,n).read_bytes()),(ip,tp))
    infos,tiles=deepcopy(i0),deepcopy(t0)
    code=child(base,"raster.rb").read_text(encoding="utf-8")
    header,sep,body=code.partition("}.freeze\n")
    require(sep and header.startswith("BLUE_PALDEA_RASTER_PLAN={"),"Wrong approved raster table")
    shutil.copytree(base,out)
    rows=[]
    for mid,owner,name,path,spec in SITES:
        key=f"paldea:sv:{owner}"
        require([n for n,v in owners.items() if v["id"]==mid]==[key] and owners[key]["owner"]=="paldea"
                and owners[key]["state"]=="reserved" and mid not in infos and
                f"{mid}=>" not in header and not (base/f"Data/Map{mid}.rxdata").exists(),
                "MapID collision or changed central owner")
        art,meta=crop(archive,idx,path)
        w,h=meta["tiles"]
        floor=reviewed(art,spec)
        color=f"PaldeaApprovedGeometry{mid}"
        tile=deepcopy(tiles[1])
        slot=len(tiles)
        tile.attrs.update({"@id":slot,"@name":color.encode(),"@tileset_name":color.encode(),
                           "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b"",
                           "@passages":table([15]*385+[0]),"@priorities":table([0]*386),
                           "@terrain_tags":table([0]*386)})
        tiles.append(tile)
        planes=[[385 if (x,y) in floor else 384 for y in range(h) for x in range(w)],[0]*(w*h),[0]*(w*h)]
        raw=pack({"width":w,"height":h},slot,planes)
        m,shape,checked=read_cells(raw)
        require(shape==(w,h) and checked==sum(planes,[]) and m.attrs["@tileset_id"]==slot and
                not m.attrs["@events"] and not m.attrs["@encounter_list"],"Compiled a new entrance or changed cells")
        (out/f"Data/Map{mid}.rxdata").write_bytes(raw)
        Image.new("RGBA",(256,32)).save(out/"Graphics/Tilesets"/(color+".png"))
        target=out/"Graphics/Pictures"/f"PaldeaApproved{mid}"
        boxes=pages(art,target)
        header+=",\n"+f"{mid}=>"+json.dumps([w,h,boxes])
        infos[mid]=RubyObject("RPG::MapInfo",{"@name":(name+" [QA]").encode(),
            "@order":max(v.attrs["@order"] for v in infos.values())+1,"@parent_id":0,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        rows.append({"mapid":mid,"grid":[w,h],"sha256":meta["sha256"],"anchor":spec[3],
                     "dry_cells":len(floor),"door_open":False})
    ni,nt=serialize(infos),serialize(tiles)
    require(loads(ni)==infos and loads(nt)==tiles and set(infos)-set(i0)=={spec[0] for spec in SITES} and
            all(infos[k]==v for k,v in i0.items()) and tiles[:len(t0)]==t0,"Unrelated shared records changed")
    (out/ip).write_bytes(ni)
    (out/tp).write_bytes(nt)
    (out/"raster.rb").write_text(header+sep+body,encoding="utf-8")
    subprocess.run(["ruby","-c",str(out/"raster.rb")],check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes()
                for p in (base/"Data").iterdir() if "Data/"+p.name not in (ip,tp)),"Prior native map changed")
    (out/"west-east-terrain-receipt.json").write_text(json.dumps({"maps":rows,"new_approved_arts_mounted":3,
        "portals":0,"gyms_playable":0,"campaign_installed":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_WEST_EAST_STATIC_OK",*(row["mapid"] for row in rows),sum(row["dry_cells"] for row in rows))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","out"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
