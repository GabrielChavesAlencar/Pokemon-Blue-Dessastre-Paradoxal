"""Extend the approved South Province canyon road to Klawf's two outdoor approaches."""
import argparse
import json
from pathlib import Path
import shutil
import struct

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import RubyData,serialize
from stage_approved_cove_descent import samples
from stage_approved_opening_art import child,require
from stage_approved_provincial_approaches import shortest

MID=8014
SOURCE="exteriores/15-paldea-south-area-3/mapa.png"
ART="cavernas/a05-herba-doce-klawf/mapa.png"
ROAD={(203,176,132),(181,155,104),(145,125,88)}
TURNS={(26,19),(27,17),(28,16),(31,16),(35,15),(38,14),(40,16),(41,17),(42,17),(42,16)}
LAND=(3,25)
START=(12,26)
CLIFF=(33,15)
CHASE=(41,17)
SEALED_MOUTH=(42,12)

def permitted(x,y,pixel):
    r,g,b=pixel
    if pixel in ROAD or (170<=r<=219 and 38<=r-g<=45 and 36<=g-b<=55): return True
    # Locally reviewed shoulders around the existing clinic and on narrow turns.
    if 18<=x<=24 and 22<=y<=24 and 130<=r<=196 and 36<=r-g<=46 and 26<=g-b<=53: return True
    if 26<=x<=28 and 16<=y<=19 and 188<=r<=204 and 42<=r-g<=48 and 48<=g-b<=55: return True
    return 40<=x<=43 and 13<=y<=17 and 196<=r<=218 and 34<=r-g<=44 and 51<=g-b<=62

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA build")
    gates=json.loads(child(base,"provincial-travel-receipt.json").read_bytes())
    chambers=json.loads(child(base,"provincial-caves-and-eatery-receipt.json").read_bytes())
    nested=[s for row in chambers["maps"] if row["mapid"]==MID for s in row["sectors"] if s["file"]==ART]
    require(len(nested)==1 and not nested[0]["portal_open"] and not chambers["campaign_installed"] and
            len(gates["transfers"])==4 and not gates["campaign_installed"],"No recorded sealed canyon")
    index=json.loads(child(archive,"index.json").read_bytes())["maps"]
    im,meta=crop(archive,index,SOURCE)
    im=im.convert("RGB")
    rel=f"Data/Map{MID}.rxdata"
    raw=child(base,rel).read_bytes()
    m,(w,h),cells=read_cells(raw)
    old,_,prior=read_cells(raw)
    sw,sh=meta["tiles"]
    events={(e.attrs["@x"],e.attrs["@y"]) for e in m.attrs["@events"].values()}
    floor={(i%w,i//w) for i,c in enumerate(cells[:w*h]) if c==385}
    require((sw,sh)==(68,48) and w>sw and h>=sh and (2,25) in events and not m.attrs["@encounter_list"],
            "Canyon must retain its return and isolated sectors")
    candidate={(x,y) for x in range(10,46) for y in range(13,28)
               if sum(permitted(x,y,c) for c in samples(im,(x,y)))>=(18 if (x,y) in TURNS else 25)}
    old_land=connected(floor-events,LAND)
    require(START in old_land and SEALED_MOUTH not in floor,"Canyon approach or sealed mouth shifted")
    path1=shortest((old_land|candidate)-events,START,CLIFF)
    path2=shortest((old_land|candidate)-events,START,CHASE)
    require(28<=len(path1)<=40 and 39<=len(path2)<=54 and
            all(0<x<sw-1 and 0<y<sh-1 for x,y in path1+path2),"Road crossed an unrelated sector")
    add=set(path1+path2)-floor
    exterior=connected((floor|add)-events,LAND)
    cave=tuple(nested[0]["anchor"])
    require(CLIFF in exterior and CHASE in exterior and SEALED_MOUTH not in exterior and
            cave not in exterior and len(connected(floor,cave))==nested[0]["dry_cells"],
            "Outdoor road opened Klawf's cave, or changed the sealed chamber")
    for x,y in add:
        k=x+y*w
        require(cells[k]==384 and cells[k+w*h]==cells[k+2*w*h]==0,"Road overwrites an authored layer")
        cells[k]=385
    m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
    data=serialize(m,EVENT_CLASSES)
    after,_,tested=read_cells(data)
    require(after==m and after.attrs["@events"]==old.attrs["@events"] and
            {i for i,(a,b) in enumerate(zip(tested,prior)) if a!=b}=={x+y*w for x,y in add},
            "A prior Paldea path or event changed")
    shutil.copytree(base,out)
    (out/rel).write_bytes(data)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if "Data/"+f.name!=rel),"Unrelated map or shared record changed")
    (out/"klawf-approach-receipt.json").write_text(json.dumps({"mapid":MID,"cliff":CLIFF,"chase":CHASE,
       "sealed_mouth":SEALED_MOUTH,"cave_anchor":cave,"outdoor_tiles_added":len(add),
       "new_approved_arts_mounted":0,"portals":0,"native_battles":0,"campaign_installed":False},
       indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_KLAWF_APPROACH_STATIC_OK",MID,len(add),"cave_sealed")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","archive","out"): p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
