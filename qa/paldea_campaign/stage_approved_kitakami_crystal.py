"""Stage Crystal Pool on the exact Oni Mountain inset, preserving previous Den traffic."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess

from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES,event_page
from mount_approved_cabo_poco_path import ROOT,RubyData
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from stage_approved_cove_descent import actor,samples
from stage_approved_farewell_gate import command
from stage_approved_kitakami_signs import route
from stage_approved_opening_art import child,require

ONI,POOL=8076,8080
STONE={(241,234,213),(255,250,229),(234,224,199),(220,206,177),(181,167,141),(210,193,161),
       (219,205,179),(232,224,202),(229,217,184),(197,183,162)}
SITES={
 ONI:("oni_mountain","55-oni-mountain",(57,71,46,55),(63,48),[(62,51)],24),
 POOL:("crystal_pool","56-crystal-pool",(4,23,2,22),(12,3),[(9,20),(15,6),(14,7)],70),
}
ACTORS={
 "go":(ONI,(62,52),(62,51),"Oni Mountain path to Crystal Pool",(POOL,12,3,2),""),
 "return":(POOL,(12,2),(12,3),"Crystal Pool path back to Oni Mountain",(ONI,62,51,8),""),
 "carmine":(POOL,(16,6),(15,6),"Carmine waits at Crystal Pool",None,"trainer_PALDEA_QA_CARMINE"),
 "collect":(POOL,(15,7),(14,7),"Place where Milotic left the Crystal Cluster",None,""),
}

def stage(base,archive,out):
    base,archive=(n.resolve(strict=True) for n in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Fresh QA destination required")
    lead=json.loads(child(base,"kitakami-final-sign-source.json").read_bytes())
    require(lead["requires_mask_handed_in"] and not lead["campaign_installed"] and not lead["crystal_pool_open"],
            "Expected signed fieldwork completion and sealed Crystal Pool")
    entries=json.loads(child(archive,"index.json").read_bytes())["maps"]
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    art,maps,info={}, {}, {}
    for mid,(owner,tag,*_) in SITES.items():
        require([k for k,v in owners.items() if v["id"]==mid]==["paldea:sv:"+owner],"Wrong map owner")
        img,meta=crop(archive,entries,f"exteriores/{tag}/mapa.png")
        m,shape,cells=read_cells(child(base,f"Data/Map{mid}.rxdata").read_bytes())
        require(shape==tuple(meta["tiles"]),"Crystal Pool approved geometry mismatch")
        maps[mid]=(m,deepcopy(m.attrs["@events"]),shape,cells)
        art[mid]=img.convert("RGB")
    match=sum(art[ONI].getpixel((x+51*32,y+50*32))==art[POOL].getpixel((x,y))
              for x in range(13,art[POOL].width,32) for y in range(19,art[POOL].height,32))
    require(match==841,"Crystal Pool inset lost its exact mountain overlap")
    for mid,(m,past,(w,h),cells) in maps.items():
        _,__,(l,r,t,b),start,stops,max_add=SITES[mid]
        occupied={(ev.attrs["@x"],ev.attrs["@y"]) for ev in past.values()}
        spots={pos for mp,pos,*_ in ACTORS.values() if mp==mid}
        require(not spots&occupied,"Crystal event overlaps existing Den campaign")
        old={(x,y) for y in range(h) for x in range(w) if cells[y*w+x]==385}
        dry={(x,y) for y in range(t,b+1) for x in range(l,r+1)
             if sum(color in STONE for color in samples(art[mid],(x,y)))>=28}
        opened=set()
        for xy in stops:
            opened|=route((old|dry)-spots-occupied,start,xy,old|opened)
        free=connected((old|opened)-spots-occupied,start)
        need=set(stops)
        if mid==ONI: need|={(105,73),(95,49),(97,49)}
        require(need<=free and len(opened-old)<=max_add,"Water, cliff or old Den path fails")
        for x,y in opened-old:
            i=y*w+x
            require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"Unrelated tile plane would change")
            cells[i]=385
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
        info[mid]={"free":free,"new":len(opened-old)}
    bind={}
    for kind,(mid,at,stance,label,go,sprite) in ACTORS.items():
        title="Paldea: "+label+" [QA]"
        require(abs(at[0]-stance[0])+abs(at[1]-stance[1])==1,"Actor stance changed")
        if go:
            to,x,y,face=go
            require((x,y) in info[to]["free"],"Bad warp landing")
            page=event_page(warp=(to,x,y))
            guard=f"PaldeaKitakamiCrystal.pass?(@event_id,get_character(0),:{kind})"
            page.attrs["@list"]=[command(*r) for r in [
                (111,0,[12,guard.encode("ascii")]),(201,1,[0,to,x,y,face,0]),(412,0,[]),(0,0,[])]]
        else:
            args="@event_id,get_character(0)"
            src=f"PaldeaKitakamiCrystal.on_carmine({args})" if kind=="carmine" else f"PaldeaKitakamiCrystal.on_scene({args},:collect)"
            page=event_page(sprite=sprite,script=src)
        require(page.attrs["@trigger"]==0 and not page.attrs["@through"],"Crystal event isn't action-bound")
        eid=actor(maps[mid][0].attrs["@events"],at,title.encode("ascii"),[page])
        bind[kind]={"mapid":mid,"id":eid,"at":at,"stance":stance,"title":title,"dest":go}
    shutil.copytree(base,out)
    for mid,(m,past,shape,cells) in maps.items():
        raw=serialize(m,EVENT_CLASSES)
        observed,dims,grid=read_cells(raw)
        require(observed==m and dims==shape and cells==grid and all(observed.attrs["@events"][id]==ev
                for id,ev in past.items()),"Existing Den or summit scene mutated")
        (out/f"Data/Map{mid}.rxdata").write_bytes(raw)
        info[mid].pop("free")
        info[mid]["map_sha256"]=sha256(raw).hexdigest()
    source=child(base,"paldea-opening-starter.rb").read_text(encoding="utf-8")
    require("module PaldeaKitakamiFinalSign\n" in source and "module PaldeaKitakamiCrystal\n" not in source,
            "Third sign module not ready")
    coords="BLUE_PALDEA_KITAKAMI_CRYSTAL={\n"+",\n".join(f'  {key}:[{r["mapid"]},{json.dumps(r["stance"])}.freeze,'
            f'{json.dumps(r["title"])}.freeze].freeze' for key,r in bind.items())+"\n}.freeze\n"
    program=out/"paldea-opening-starter.rb"
    program.write_text(source+"\n"+coords+(ROOT/"qa/paldea_campaign/paldea_kitakami_crystal.rb").read_text(encoding="utf-8"),
                       encoding="utf-8")
    subprocess.run(["ruby","-c",str(program)],check=True)
    require(all(p.read_bytes()==(out/"Data"/p.name).read_bytes() for p in (base/"Data").iterdir()
            if p.name not in {f"Map{mid}.rxdata" for mid in maps}),"Unrelated data changed")
    (out/"kitakami-crystal-source.json").write_text(json.dumps({"events":bind,"maps":info,"matching_inset_cells":match,
        "two_vs_one_carmine":True,"uncatchable_milotic":True,"native_victory_required":True,
        "physical_cluster_turn_in":True,"loyal_three_playable":False,"campaign_installed":False,"engine_tested":False},
        indent=2)+"\n",encoding="utf-8")
    print("PALDEA_KITAKAMI_CRYSTAL_STATIC_OK",len(bind),match)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("base","archive","out"): p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    stage(a.base,a.archive,a.out)
