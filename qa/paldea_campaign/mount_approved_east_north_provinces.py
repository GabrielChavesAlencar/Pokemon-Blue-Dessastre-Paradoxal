"""Mount six reviewed East/North Province dry corridors without opening borders."""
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

ROAD={(198,171,114),(145,125,88),(181,155,104)}
SITES=[
    (8021,"province_10","Província Leste 1","exteriores/19-paldea-east-area-1/mapa.png",
     ((22,31,4,19),ROAD,25,(26,8),(30,19),16)),
    (8022,"province_11","Província Leste 2","exteriores/20-paldea-east-area-2/mapa.png",
     ((22,29,34,47),ROAD,25,(24,46),(29,35),22)),
    (8023,"province_12","Província Leste 3","exteriores/21-paldea-east-area-3/mapa.png",
     ((40,54,29,41),{(203,176,132),(145,125,88),(181,155,104)},25,(48,37),(54,30),14)),
    (8024,"province_13","Província Norte 1","exteriores/25-paldea-north-area-1/mapa.png",
     ((13,23,33,51),ROAD,25,(13,51),(23,33),29)),
    (8025,"province_14","Província Norte 2","exteriores/26-paldea-north-area-2/mapa.png",
     ((35,54,9,15),ROAD,25,(36,9),(54,15),28)),
    (8026,"province_15","Província Norte 3","exteriores/27-paldea-north-area-3/mapa.png",
     ((24,28,33,39),ROAD,25,(26,33),(26,39),7)),
]

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    lead=json.loads(child(base,"south-west-provinces-terrain-receipt.json").read_bytes())
    require(lead["new_approved_arts_mounted"]==6 and lead["portals"]==0 and not lead["campaign_installed"],
            "Expected earlier sealed cohorts preserved")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    registry_plan={x["key"]:x for x in json.loads((ROOT/"qa/mapid_lab/paldea_lab_candidate.json").read_bytes())["maps"]}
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
        require(registry_plan[key]["source_code"]==f"P{mid-8011:02}" and
                registry_plan[key]["id"]==mid and [n for n,v in owners.items() if v["id"]==mid]==[key] and owners[key]["owner"]=="paldea"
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
    (out/"east-north-provinces-terrain-receipt.json").write_text(json.dumps({"maps":rows,"new_approved_arts_mounted":6,
        "portals":0,"gyms_playable":0,"campaign_installed":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_EAST_NORTH_PROVINCES_STATIC_OK",*(row["mapid"] for row in rows),sum(row["dry_cells"] for row in rows))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","out"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
