"""Verify local Cascarrafa and Porto Marinada walkways for Kofu without opening town links."""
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

PORT=8007
CITY=8006
PORT_ART="exteriores/08-portomarinada/mapa.png"
CITY_ART="exteriores/07-cascarrafa/mapa.png"
HALL_ART="interiores/12-paldea-12-recepcao-cascarrafa/mapa.png"
PORT_COLORS={(206,220,206),(200,212,194),(117,136,132),(225,232,230)}
CITY_COLORS={(199,214,209),(225,232,230),(186,211,213),(197,209,208),(151,185,200),
             (232,238,234),(227,236,227),(118,138,112),(129,144,148)}
HALL_COLORS={(171,177,169),(159,164,157),(172,173,162),(166,173,167),(168,170,158),
             (142,153,144),(170,179,166),(128,138,134),(207,213,198),(104,116,118),
             (124,138,130),(200,210,197),(201,207,189),(133,145,140)}

def grid(im,box,tones,cut):
    x0,y0,x1,y1=box
    return {(x,y) for x in range(x0,x1+1) for y in range(y0,y1+1)
            if sum(c in tones for c in samples(im,(x,y)))>=cut}

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA build")
    earlier=json.loads(child(base,"gym-upper-terrain-receipt.json").read_bytes())
    coast=json.loads(child(base,"west-east-terrain-receipt.json").read_bytes())
    where=[x for x in earlier["maps"] if x["mapid"]==CITY]
    require(len(where)==1 and not where[0]["linked"] and not earlier["campaign_installed"] and
            any(x["mapid"]==PORT for x in coast["maps"]) and not coast["campaign_installed"],"Missing sealed Kofu base")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    pictures={}
    for art in (CITY_ART,HALL_ART,PORT_ART):
        bitmap,_=crop(archive,idx,art)
        pictures[art]=bitmap.convert("RGB")
    shutil.copytree(base,out)
    proof={}
    for mid in (CITY,PORT):
        file=f"Data/Map{mid}.rxdata"
        raw=child(base,file).read_bytes()
        m,(w,h),data=read_cells(raw)
        orig,_,old=read_cells(raw)
        require(not m.attrs["@events"] and not m.attrs["@encounter_list"],"Existing Kofu owner contents changed")
        was={(i%w,i//w) for i,v in enumerate(data[:w*h]) if v==385}
        if mid==PORT:
            market=grid(pictures[PORT_ART],(28,21,47,44),PORT_COLORS,31)
            front=shortest(was|market,(35,22),(29,40))
            require(21<=len(front)<=29 and (29,39) not in was|market,
                    "Market walking path would create a door or leave the approved apron")
            add=set(front)-was
            proof[str(mid)]={"paths":[{"anchor":(35,22),"stance":(29,40),"marker":(29,39),
                                      "steps":len(front)-1}],"added":len(add)}
        else:
            require((w,h)==tuple(where[0]["grid"]) and (w,h)==(105,74),"Reception offset changed")
            outer=grid(pictures[CITY_ART],(15,37,34,42),CITY_COLORS,29)
            front=shortest(was|outer,(15,39),(33,42))
            require(20<=len(front)<=30,"Cascarrafa apron changed")
            hall=grid(pictures[HALL_ART],(15,8,17,17),HALL_COLORS,34)
            hx,hy=70,2
            upper={(x+hx,y+hy) for x,y in hall}
            old_reception=tuple(where[0]["reception_front"])
            target=(87,10)
            walk=shortest(was|upper,old_reception,target)
            require(10<=len(walk)<=16 and target not in connected(was|outer|upper,(15,39)),
                    "Closed reception unexpectedly crosses to town")
            add=set(front+walk)-was
            proof[str(mid)]={"paths":[{"anchor":(15,39),"stance":(33,42),"steps":len(front)-1},
                            {"anchor":old_reception,"stance":target,"steps":len(walk)-1}],"added":len(add)}
        for x,y in add:
            n=x+y*w
            require(0<x<w-1 and 0<y<h-1 and data[n]==384 and data[n+w*h]==data[n+2*w*h]==0,
                    "Kofu apron would overwrite authored data")
            data[n]=385
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(data))+struct.pack(f"<{len(data)}H",*data))
        encoded=serialize(m,EVENT_CLASSES)
        tested,_,now=read_cells(encoded)
        require(tested==m and tested.attrs["@events"]==orig.attrs["@events"] and
                {i for i,(v,z) in enumerate(zip(old,now)) if v!=z}=={x+y*w for x,y in add},
                "Existing event or unrelated terrain changed")
        (out/file).write_bytes(encoded)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f.name not in {"Map8006.rxdata","Map8007.rxdata"}),"An unrelated map or shared table changed")
    (out/"kofu-approaches-receipt.json").write_text(json.dumps({"maps":proof,"portals":0,"new_arts":0,
       "auction_live":False,"engine_tested":False,"campaign_installed":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_KOFU_APPROACHES_STATIC_OK",len(proof),sum(v["added"] for v in proof.values()))

if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("base","archive","out"): a.add_argument("--"+k,type=Path,required=True)
    args=a.parse_args()
    stage(args.base,args.archive,args.out)
