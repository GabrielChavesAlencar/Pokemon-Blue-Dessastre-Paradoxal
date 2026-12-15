"""Stage approved, disconnected sectors on their existing QA MapIDs."""
from copy import deepcopy
import json
import shutil
import subprocess

from PIL import Image
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT,table,pack,loads,serialize,RubyObject
from mount_approved_gym_towns import crop,reviewed
from mount_approved_player_home import connected
from mount_approved_treasure_south import pages
from stage_approved_opening_art import child,require

def shade(lo,hi,rg,gb):
    return {(r,r-d,r-d-e) for r in range(lo,hi+1)
            for d in range(rg[0],rg[1]+1) for e in range(gb[0],gb[1]+1)
            if 0<=r-d<=255 and 0<=r-d-e<=255}

def stage_group(base,archive,out,sites,entry_receipt,prior_count,receipt,marker):
    base,archive=(d.resolve(strict=True) for d in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    if entry_receipt is None:
        require(prior_count==0 and sorted(p.name for p in (base/"Data").iterdir())==
                ["MapInfos.rxdata","Tilesets.rxdata"],"Independent geometry requires only stock index and tilesets")
    else:
        lead=json.loads(child(base,entry_receipt).read_bytes())
        require(lead["new_approved_arts_mounted"]==prior_count and lead["portals"]==0 and not lead["campaign_installed"],
                "Expected the previous sealed batch")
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
    used=set()
    approved_entries=set()
    expected_ids={mid for mid,_,_,_ in sites}
    require(len(expected_ids)==len(sites),"Repeated MapID")
    for mid,owner,name,parts in sites:
        key=f"paldea:sv:{owner}"
        require([n for n,v in owners.items() if v["id"]==mid]==[key] and owners[key]["owner"]=="paldea"
                and owners[key]["state"]=="reserved" and mid not in infos and
                f"{mid}=>" not in header and not (base/f"Data/Map{mid}.rxdata").exists(),
                "MapID collision or changed central owner")
        records=[]
        pieces=[]
        floor=set()
        offset=0
        for path,spec in parts:
            require(path not in used,"Repeated approved source")
            used.add(path)
            matches=[i for i,entry in enumerate(idx) if any(a['file']==path for a in entry['files'])]
            require(len(matches)==1,'Expected one approved archive entry per sector')
            approved_entries.add(matches[0])
            art,meta=crop(archive,idx,path)
            w,h=meta["tiles"]
            world={(x+offset,y) for x,y in reviewed(art,spec)}
            anchor=(spec[3][0]+offset,spec[3][1])
            floor.update(world)
            records.append({"file":path,"sha256":meta["sha256"],"tiles":[w,h],"offset":[offset,0],
                            "anchor":anchor,"dry_cells":len(world),"portal_open":False})
            pieces.append((art,offset,world,anchor))
            offset+=w+6
        width=offset-6
        height=max(art.height//32 for art,_,_,_ in pieces)
        canvas=Image.new("RGBA",(width*32,height*32))
        for art,start,part,anchor in pieces:
            canvas.paste(art,(start*32,0))
            require(connected(floor,anchor)==part and
                    canvas.crop((start*32,0,start*32+art.width,art.height)).tobytes()==art.tobytes(),
                    "Approved pixels changed or isolated sectors became connected")
        color=f"PaldeaApprovedGeometry{mid}"
        tile=deepcopy(tiles[1])
        slot=len(tiles)
        tile.attrs.update({"@id":slot,"@name":color.encode(),"@tileset_name":color.encode(),
                           "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b"",
                           "@passages":table([15]*385+[0]),"@priorities":table([0]*386),
                           "@terrain_tags":table([0]*386)})
        tiles.append(tile)
        size=width*height
        planes=[[385 if (x,y) in floor else 384 for y in range(height) for x in range(width)],[0]*size,[0]*size]
        raw=pack({"width":width,"height":height},slot,planes)
        m,shape,checked=read_cells(raw)
        require(shape==(width,height) and checked==sum(planes,[]) and m.attrs["@tileset_id"]==slot and
                not m.attrs["@events"] and not m.attrs["@encounter_list"],"Compiled a new entrance or changed cells")
        (out/f"Data/Map{mid}.rxdata").write_bytes(raw)
        Image.new("RGBA",(256,32)).save(out/"Graphics/Tilesets"/(color+".png"))
        boxes=pages(canvas,out/"Graphics/Pictures"/f"PaldeaApproved{mid}")
        separator = "" if header.rstrip()=="BLUE_PALDEA_RASTER_PLAN={" else ",\n"
        header+=separator+f"{mid}=>"+json.dumps([width,height,boxes])
        infos[mid]=RubyObject("RPG::MapInfo",{"@name":(name+" [QA]").encode(),
            "@order":max(v.attrs["@order"] for v in infos.values())+1,"@parent_id":0,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
        rows.append({"mapid":mid,"grid":[width,height],"sectors":records})
    ni,nt=serialize(infos),serialize(tiles)
    require(loads(ni)==infos and loads(nt)==tiles and set(infos)-set(i0)==expected_ids and
            all(infos[k]==v for k,v in i0.items()) and tiles[:len(t0)]==t0,"Unrelated shared records changed")
    (out/ip).write_bytes(ni)
    (out/tp).write_bytes(nt)
    (out/"raster.rb").write_text(header+sep+body,encoding="utf-8")
    subprocess.run(["ruby","-c",str(out/"raster.rb")],check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes()
                for p in (base/"Data").iterdir() if "Data/"+p.name not in (ip,tp)),"Prior native map changed")
    (out/receipt).write_text(json.dumps({"maps":rows,"new_approved_arts_mounted":len(approved_entries),"mounted_sectors":len(used),
        "portals":0,"campaign_installed":False},indent=2)+"\n",encoding="utf-8")
    print(marker,len(approved_entries),len(rows),sum(s["dry_cells"] for row in rows for s in row["sectors"]))
