"""Add two staircase interactions without making the railing walkable."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct

from PIL import Image
from connect_approved_poco_seam import read_cells
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData, serialize
from build_johto_events import EVENT_CLASSES, event_page, ruby
from stage_approved_opening_art import child, require

MID=8027
UPPER=((11,9),(11,8),(10,8),(9,8),(8,8),(7,8),(6,8),(5,8),(5,7),(5,6),(5,5))
LOWER=((23,12),(24,12))
PLAN=(
    ("interiores/01-cabo-poco-quarto-2f/mapa.png",(2,2),(22,15),UPPER,(4,5),(5,5)),
    ("interiores/02-cabo-poco-terreo/mapa.png",(28,2),(38,17),LOWER,(24,11),(24,12)),
)

def check_art(archive,plan):
    rel,offset,grid,path,threshold,approach=plan
    inv=json.loads(child(archive,"index.json").read_bytes())
    row,=[r for r in inv["maps"] if any(f["file"]==rel for f in r["files"])]
    f,=[f for f in row["files"] if f["file"]==rel]
    png=child(archive,rel)
    require(row["status"]=="aprovado-visual" and not row["integrated"] and
            sha256(png.read_bytes()).hexdigest()==f["sha256"] and tuple(f["tiles"])==grid,
            "Staircase art is not the approved PNG")
    with Image.open(png) as src:
        im=src.convert("RGBA")
    require(im.size==(32*grid[0],32*grid[1]) and approach in path,"Wrong staircase grid")
    for x,y in (*path,threshold):
        pixels=[im.getpixel((x*32+a,y*32+b)) for a in (8,16,24) for b in (8,16,24)]
        require(all(p[3]==255 for p in pixels),"Staircase anchored to an empty tile")
    return tuple((offset[0]+x,offset[1]+y) for x,y in path),tuple(a+b for a,b in zip(offset,threshold)),tuple(a+b for a,b in zip(offset,approach))

def prepare(base,archive,out):
    base,archive=base.resolve(strict=True),archive.resolve(strict=True)
    require(not out.exists() and not out.resolve().is_relative_to(base),"Need new QA output")
    receipt=json.loads(child(base,"opening-transfers-receipt.json").read_bytes())
    require(receipt["reciprocal_pairs"]==2 and receipt["event_count"]==4 and not receipt["campaign_installed"] and
            not receipt["stairs_linked"],"Expected the composed and uninstalled QA fixture")
    filename=f"Data/Map{MID}.rxdata"
    raw=child(base,filename).read_bytes()
    m,(w,h),cells=read_cells(raw)
    prior,_,sealed=read_cells(raw)
    require((w,h)==(68,21) and set(m.attrs["@events"])=={1} and not m.attrs["@encounter_list"],
            "Home must have only the existing front-door event")
    upper,lower=(check_art(archive,p) for p in PLAN)
    touched=set()
    for corridor,threshold,approach in (upper,lower):
        for x,y in corridor:
            i=x+y*w
            require(0<x<w-1 and 0<y<h-1 and cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,
                    "House corridor hits an unreviewed tile")
            cells[i]=385
            touched.add(i)
        x,y=threshold
        require(cells[x+y*w]==384 and abs(x-approach[0])+abs(y-approach[1])==1,
                "The staircase action must face a blocked tile")
    walk={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
    require((13,13) in connected(walk,upper[2]) and (51,16) in connected(walk,lower[2]) and
            lower[2] not in connected(walk,upper[2]),"Unconnected approach or unintended floor overlap")
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+
          struct.pack(f"<{len(cells)}H",*cells))
    rows=[]
    for trigger,dest in ((upper,lower),(lower,upper)):
        _,(x,y),_=trigger
        _,_,(ax,ay)=dest
        face=2 if trigger==upper else 6
        ev=event_page(warp=(MID,ax,ay),touch=False)
        ev.attrs["@list"][0].attrs["@parameters"]=[0,MID,ax,ay,face,0]
        eid=max(m.attrs["@events"])+1
        m.attrs["@events"][eid]=ruby("RPG::Event",id=eid,name=b"Cabo Poco stairs [QA]",x=x,y=y,pages=[ev])
        rows.append({"event":eid,"tile":[x,y],"arrival":[ax,ay],"facing":face,"trigger":"action"})
    built=serialize(m,EVENT_CLASSES)
    saved,_,now=read_cells(built)
    require(saved==m and saved.attrs["@events"][1]==prior.attrs["@events"][1] and
            {i for i,(a,b) in enumerate(zip(sealed,now)) if a!=b}==touched,"Did not preserve front door or corridor")
    for r in rows:
        x,y=r["tile"]
        page=saved.attrs["@events"][r["event"]].attrs["@pages"][0].attrs
        require(now[x+y*w]==384 and page["@trigger"]==0 and not page["@through"] and
                [(c.attrs["@code"],c.attrs["@parameters"]) for c in page["@list"]]==
                [(201,[0,MID,*r["arrival"],r["facing"],0]),(0,[])],"Unexpected staircase transfer")
    shutil.copytree(base,out)
    (out/filename).write_bytes(built)
    for f in (base/"Data").iterdir():
        if f.name!=f"Map{MID}.rxdata":
            require(f.read_bytes()==(out/"Data"/f.name).read_bytes(),"Unrelated map or shared table was changed")
    (out/"home-stairs-receipt.json").write_text(json.dumps({
        "mapid":MID,"stairs":rows,"added_dry_tiles":len(touched),"front_door_preserved":True,
        "engine_tested":False,"campaign_activated":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_HOME_STAIRS_STATIC_OK",MID,len(touched),"reciprocal-action")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("base","archive","out"):
        p.add_argument("--"+key,type=Path,required=True)
    a=p.parse_args()
    prepare(a.base,a.archive,a.out)
