"""Append sealed approved sectors to existing QA maps without moving prior tiles or events."""
from copy import deepcopy
import json
import re
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory
from pathlib import Path

from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT, loads
from mount_approved_gym_towns import crop, reviewed
from mount_approved_player_home import connected
from mount_approved_treasure_south import pages
from paldea_cabo_poco import RubyData, serialize
from build_johto_events import EVENT_CLASSES
from stage_approved_opening_art import child, require

def append_sectors(base,archive,out,sites,prior_receipt,prior_count,receipt,marker):
    base,archive=(d.resolve(strict=True) for d in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use a fresh QA output")
    prior=json.loads(child(base,prior_receipt).read_bytes())
    require(prior["new_approved_arts_mounted"]==prior_count and prior["portals"]==0 and
            not prior["campaign_installed"],"Missing previous sealed geometry")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    infos=loads(child(base,"Data/MapInfos.rxdata").read_bytes())
    raster=child(base,"raster.rb").read_text(encoding="utf-8")
    prefix,sep,body=raster.partition("}.freeze\n")
    require(sep and prefix.startswith("BLUE_PALDEA_RASTER_PLAN={"),"Wrong raster table")
    shutil.copytree(base,out)
    ids={m for m,_,_ in sites}
    require(len(ids)==len(sites),"Repeated source map")
    entries={}
    used_files=set()
    rows=[]
    changed=set()
    for mid,owner,parts in sites:
        key=f"paldea:sv:{owner}"
        require(mid in infos and [k for k,v in owners.items() if v["id"]==mid]==[key] and
                owners[key]["owner"]=="paldea" and owners[key]["state"]=="reserved","Central owner no longer matches")
        name=f"Data/Map{mid}.rxdata"
        original=child(base,name).read_bytes()
        m,(w,h),old=read_cells(original)
        before=deepcopy(m.attrs)
        require(not m.attrs.get("@encounter_list"),"This compiler does not change encounter-related maps")
        regex=rf"(?m)^({mid}=>)(\[.*\])(?=,?$)"
        found=list(re.finditer(regex,prefix))
        require(len(found)==1,"Expected one existing raster row")
        match=found[0]
        rw,rh,boxes=json.loads(match.group(2))
        require((rw,rh)==(w,h) and all(0<=a<c<=w*32 and 0<=b<d<=h*32 for a,b,c,d in boxes),
                "Old raster and collision dimensions differ")
        picture=out/"Graphics"/"Pictures"/f"PaldeaApproved{mid}"
        old_png=sorted(picture.glob("*.png"))
        require([f.name for f in old_png]==[f"{i:03}.png" for i in range(len(boxes))],"Unexpected prior raster pages")
        records=[]
        added=set()
        cursor=w+6
        top=h
        for path,spec in parts:
            expected=[n for n,v in enumerate(idx) if any(a["file"]==path for a in v["files"])]
            require(len(expected)==1 and path not in used_files,"An approved file was counted twice")
            key_index=expected[0]
            require(entries.get(key_index,mid)==mid,"An approved sheet cannot have multiple owners")
            entries[key_index]=mid
            used_files.add(path)
            art,meta=crop(archive,idx,path)
            sw,sh=meta["tiles"]
            dry={(x+cursor,y) for x,y in reviewed(art,spec)}
            spawn=(spec[3][0]+cursor,spec[3][1])
            require(connected(dry,spawn)==dry and not added&dry and all(x>=w+6 for x,_ in dry),
                    "New sector is not sealed")
            added.update(dry)
            with TemporaryDirectory(dir=out) as folder:
                p=Path(folder)/"chunks"
                chunks=pages(art,p)
                for i,(a,b,c,d) in enumerate(chunks):
                    shutil.copyfile(p/f"{i:03}.png",picture/f"{len(boxes):03}.png")
                    boxes.append([a+cursor*32,b,c+cursor*32,d])
            records.append({"file":path,"sha256":meta["sha256"],"tiles":[sw,sh],"offset":[cursor,0],
                            "dry_cells":len(dry),"anchor":spawn,"portal_open":False})
            cursor+=sw+6
            top=max(top,sh)
        new_w=cursor-6
        v=new_w*top
        require(new_w<=990 and len(boxes)<=990,"QA atlas would exceed conservative limits")
        n=[384]*v+[0]*(v*2)
        for plane in range(3):
            for y in range(h):
                src=plane*w*h+y*w
                dst=plane*v+y*new_w
                n[dst:dst+w]=old[src:src+w]
        for x,y in added:
            n[y*new_w+x]=385
        m.attrs["@width"],m.attrs["@height"]=new_w,top
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,new_w,top,3,len(n))+
                                  struct.pack(f"<{len(n)}H",*n))
        payload=serialize(m,EVENT_CLASSES)
        after,grid,reloaded=read_cells(payload)
        ignored={"@width","@height","@data"}
        require(grid==(new_w,top) and reloaded==n and
                {k:z for k,z in after.attrs.items() if k not in ignored}==
                {k:z for k,z in before.items() if k not in ignored},"Existing map events or metadata changed")
        require(all(reloaded[plane*v+y*new_w:plane*v+y*new_w+w]==old[plane*w*h+y*w:plane*w*h+y*w+w]
                    for plane in range(3) for y in range(h)),"Old tile coordinates moved")
        require(all(f.read_bytes()==(base/f.relative_to(out)).read_bytes() for f in old_png),
                "Raster overwrote prior approved pixels")
        (out/name).write_bytes(payload)
        changed.add(name)
        prefix=prefix[:match.start(2)]+json.dumps([new_w,top,boxes])+prefix[match.end(2):]
        rows.append({"mapid":mid,"previous_grid":[w,h],"grid":[new_w,top],"sectors":records})
    (out/"raster.rb").write_text(prefix+sep+body,encoding="utf-8")
    subprocess.run(["ruby","-c",str(out/"raster.rb")],check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes() for p in (base/"Data").iterdir()
                if "Data/"+p.name not in changed),"An unrelated map or shared table changed")
    (out/receipt).write_text(json.dumps({"maps":rows,"new_approved_arts_mounted":len(entries),"mounted_sectors":len(used_files),"portals":0,
                           "campaign_installed":False},indent=2)+"\n",encoding="utf-8")
    print(marker,len(entries),len(rows),sum(s["dry_cells"] for row in rows for s in row["sectors"]))
