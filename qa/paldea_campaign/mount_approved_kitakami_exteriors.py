"""Mount ten further approved Kitakami exterior sectors without opening DLC travel."""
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
    (8073,"kitakami_hall","Kitakami Hall","exteriores/47-kitakami-hall/mapa.png",
     ((11,16,20,24),{(201,184,135),(194,176,122),(199,190,170),(152,172,100),(152,180,105)},28,(11,22),(16,20),14)),
    (8066,"wistful_fields","Wistful Fields","exteriores/48-wistful-fields/mapa.png",
     ((15,24,72,92),{(115,157,101),(201,184,135),(194,176,122)},28,(15,72),(15,92),140)),
    (8067,"mossfell_confluence","Mossfell Confluence","exteriores/49-mossfell-confluence/mapa.png",
     ((5,13,38,46),{(152,172,100),(166,180,109),(123,169,104),(201,184,135),(194,176,122)},28,(6,43),(13,42),15)),
    (8068,"fellhorn_gorge","Fellhorn Gorge","exteriores/50-fellhorn-gorge/mapa.png",
     ((7,12,28,39),{(151,173,96),(201,184,135),(194,176,122)},28,(7,32),(12,39),28)),
    (8069,"paradise_barrens","Paradise Barrens","exteriores/51-paradise-barrens/mapa.png",
     ((28,48,28,39),{(168,156,137),(229,218,192),(197,183,162),(165,154,132),(184,172,149),(189,176,156)},28,(28,28),(48,39),229)),
    (8070,"kitakami_wilds","Kitakami Wilds","exteriores/52-kitakami-wilds/mapa.png",
     ((96,109,70,80),{(152,172,100),(139,175,102)},28,(96,70),(102,80),123)),
    (8071,"timeless_woods","Timeless Woods","exteriores/53-timeless-woods/mapa.png",
     ((24,38,24,37),{(86,126,79),(166,170,128),(166,165,117)},28,(30,24),(35,32),27)),
    (8079,"infernal_pass","Infernal Pass","exteriores/54-infernal-pass/mapa.png",
     ((13,22,39,60),{(191,169,136),(225,215,188),(203,183,153),(234,224,199),(220,206,177),(241,231,204)},28,(13,39),(22,60),185)),
    (8076,"oni_mountain","Oni Mountain","exteriores/55-oni-mountain/mapa.png",
     ((50,64,48,54),{(210,193,161),(241,234,213),(234,224,199),(220,206,177)},28,(50,48),(63,48),90)),
    (8080,"crystal_pool","Crystal Pool","exteriores/56-crystal-pool/mapa.png",
     ((9,19,20,22),{(241,234,213),(255,250,229)},28,(9,20),(19,20),28)),
]

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    lead=json.loads(child(base,"blueberry-terrain-receipt.json").read_bytes())
    require(lead["new_approved_arts_mounted"]==6 and lead["portals"]==0 and not lead["campaign_installed"],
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
    (out/"kitakami-exteriors-terrain-receipt.json").write_text(json.dumps({"maps":rows,"new_approved_arts_mounted":10,
        "portals":0,"gyms_playable":0,"campaign_installed":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_KITAKAMI_EXTERIORS_STATIC_OK",*(row["mapid"] for row in rows),sum(row["dry_cells"] for row in rows))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","out"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
