"""Stage the approved Blueberry exterior and four Terarium biomes with travel sealed."""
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

def shade(lo,hi,rg,gb):
    return {(r,r-d,r-d-e) for r in range(lo,hi+1)
            for d in range(rg[0],rg[1]+1) for e in range(gb[0],gb[1]+1)
            if 0<=r-d<=255 and 0<=r-d-e<=255}

SITES=[
    (8081,"blueberry_academy","Entrada da Academia Blueberry","exteriores/57-entrada-academia-blueberry/mapa.png",
     ((31,36,32,35),{(197,217,218),(239,241,230),(188,225,228)},27,(31,33),(35,35),19)),
    (8086,"central_plaza","Praça Central do Terário","exteriores/58-praca-central-terario/mapa.png",
     ((30,34,19,24),{(162,209,209)},27,(30,19),(33,24),21)),
    (8082,"savanna_biome","Terário da Savana","exteriores/59-terario-savana/mapa.png",
     ((16,27,24,31),shade(178,215,(18,23),(55,63)),27,(17,30),(23,31),18)),
    (8083,"coastal_biome","Terário Costeiro","exteriores/60-terario-costeiro/mapa.png",
     ((19,29,40,43),shade(170,228,(18,25),(40,50)),27,(22,40),(28,43),25)),
    (8084,"canyon_biome","Terário dos Cânions","exteriores/61-terario-canions/mapa.png",
     ((33,44,4,10),shade(145,175,(19,21),(24,26)),27,(33,6),(44,10),79)),
    (8085,"polar_biome","Terário Polar","exteriores/62-terario-polar/mapa.png",
     ((34,43,49,53),shade(145,196,(-33,-12),(-13,0)),27,(38,49),(43,53),25)),
]

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    lead=json.loads(child(base,"kitakami-opening-terrain-receipt.json").read_bytes())
    require(lead["new_approved_arts_mounted"]==5 and lead["portals"]==0 and not lead["campaign_installed"],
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
    (out/"blueberry-terrain-receipt.json").write_text(json.dumps({"maps":rows,"new_approved_arts_mounted":6,
        "portals":0,"gyms_playable":0,"campaign_installed":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_BLUEBERRY_STATIC_OK",*(row["mapid"] for row in rows),sum(row["dry_cells"] for row in rows))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","out"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
