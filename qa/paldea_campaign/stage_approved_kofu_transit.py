"""Prove the mapped desert road from Cascarrafa to Porto Marinada before binding transfers."""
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
from stage_approved_kofu_approaches import PORT,CITY,PORT_ART,CITY_ART,PORT_COLORS
from stage_approved_opening_art import child,require
from stage_approved_provincial_approaches import shortest

ASADO=8034
ASADO_ART="exteriores/34-deserto-asado/mapa.png"
WEST_PORT_GRASS={(112,159,109),(102,159,117),(120,167,115),(112,167,117),(102,167,115),
                 (118,167,109),(118,149,109),(120,165,99)}
DESERT={(212,181,132),(208,174,119),(198,164,116),(188,165,118),(178,153,114),
        (178,153,116),(202,175,137),(182,162,115)}
PLANS={
 CITY:(CITY_ART,(1,38,4,40),{(199,214,209),(225,232,230)},34,(4,39),(1,39),4,6,[(0,39)]),
 PORT:(PORT_ART,(34,13,52,28),PORT_COLORS|WEST_PORT_GRASS,34,(35,22),(52,16),25,38,[(53,16)]),
 ASADO:(ASADO_ART,(1,16,80,39),DESERT,30,(1,22),(80,31),88,105,[(0,22),(81,31)]),
}

def stage(base,archive,out):
    base,archive=(p.resolve(strict=True) for p in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh QA output")
    q=json.loads(child(base,"kofu-market-receipt.json").read_bytes())
    d=json.loads(child(base,"asado-titan-chamber-receipt.json").read_bytes())
    require(q["portals"]==0 and not q["campaign_installed"] and d["portals"]==0 and not d["campaign_installed"],
            "Market and desert must preserve all other gates")
    idx=json.loads(child(archive,"index.json").read_bytes())["maps"]
    shutil.copytree(base,out)
    proof={}
    for mid,(art,box,tones,cut,start,end,minimum,maximum,markers) in PLANS.items():
        im,meta=crop(archive,idx,art)
        im=im.convert("RGB")
        rel=f"Data/Map{mid}.rxdata"
        raw=child(base,rel).read_bytes()
        m,(w,h),cells=read_cells(raw)
        original,_,prior=read_cells(raw)
        sw,sh=meta["tiles"]
        left,top,right,bottom=box
        require(w>=sw and h>=sh and all((x==0 or x==sw-1) and 0<y<sh-1 for x,y in markers),
                "Expected actual painted edges, not an arbitrary interior portal")
        events={(a.attrs["@x"],a.attrs["@y"]) for a in m.attrs["@events"].values()}
        floor={(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v==385}
        old_exterior={(x,y) for x,y in floor if 0<=x<sw and 0<=y<sh}
        require(not set(markers)&(floor|events) and not m.attrs["@encounter_list"] and
                all(sum(c in tones for c in samples(im,p))>=30 for p in markers),"Road exits differ from approved art")
        permitted={(x,y) for x in range(left,right+1) for y in range(top,bottom+1)
                   if sum(c in tones for c in samples(im,(x,y)))>=cut}
        path=shortest((old_exterior|permitted)-events,start,end)
        require(minimum<=len(path)<=maximum and all(0<x<sw-1 and 0<y<sh-1 for x,y in path),
                "A road footprint shifted or route crossing is unproven")
        added=set(path)-floor
        merged=connected((floor|added)-events,start)
        require(end in merged and all(x<sw and y<sh for x,y in merged),"A separated sector became reachable")
        if mid==PORT:
            require((29,40) in merged and (33,40) in merged,"Porto arrival cannot reach the approved market apron")
        if mid==CITY:
            require((33,42) in merged and (87,10) not in merged,"A town edge would bypass the closed gym")
        for x,y in added:
            j=x+y*w
            require(cells[j]==384 and cells[j+w*h]==cells[j+2*w*h]==0,"Another owner's cell was overwritten")
            cells[j]=385
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
        data=serialize(m,EVENT_CLASSES)
        after,_,got=read_cells(data)
        require(after==m and after.attrs["@events"]==original.attrs["@events"] and
                {j for j,(a,b) in enumerate(zip(got,prior)) if a!=b}=={y*w+x for x,y in added},
                "Unexpected progression or unrelated terrain delta")
        (out/rel).write_bytes(data)
        proof[str(mid)]={"art":art,"length":len(path)-1,"edges":markers,"start":start,"end":end,"added":len(added)}
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes() for p in (base/"Data").iterdir()
                if p.name not in {f"Map{mid}.rxdata" for mid in PLANS}),"Other maps or shared tables changed")
    (out/"kofu-transit-receipt.json").write_text(json.dumps({"routes":proof,"portals":0,"new_arts":0,
         "engine_tested":False,"campaign_installed":False},indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_KOFU_TRANSIT_STATIC_OK",len(proof),sum(q["added"] for q in proof.values()),"no_portal")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("base","archive","out"): p.add_argument("--"+k,type=Path,required=True)
    d=p.parse_args()
    stage(d.base,d.archive,d.out)
