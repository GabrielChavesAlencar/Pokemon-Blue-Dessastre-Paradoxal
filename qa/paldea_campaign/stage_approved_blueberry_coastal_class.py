"""Ship the Coastal class route on already approved maps; emit, but do not mount, habitat cells."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess

from PIL import Image, ImageDraw
from compose_approved_opening_transfers import read_cells
from build_johto_events import EVENT_CLASSES, event_page
from mount_approved_cabo_poco_path import ROOT, RubyData
from mount_approved_gym_towns import crop
from mount_approved_player_home import connected
from paldea_cabo_poco import serialize
from stage_approved_cove_descent import actor, samples
from stage_approved_farewell_gate import command
from stage_approved_opening_art import child, require

PLAZA,COASTAL=8086,8083
LANDING=(22,40)
TEACHER=(23,43)
STANCE=(24,43)
RETURN=(22,39)
COAST_PATH=(29,19)
COAST_GATE=(29,18)
TALL={(56,144,48),(160,224,192),(112,200,160),(56,88,16),(128,208,96),(184,248,136)}

ACTORS={
    "from_plaza":(PLAZA,COAST_GATE,COAST_PATH,"Central Plaza to Coastal", (COASTAL,*LANDING,2)),
    "return":(COASTAL,RETURN,LANDING,"Coastal to Central Plaza", (PLAZA,*COAST_PATH,6)),
    "teacher":(COASTAL,TEACHER,STANCE,"Coastal first outdoor lesson",None),
}

def sand(c):
    r,g,b=c
    return 182<=r<=234 and r-g==20 and g-b==45

def path(c):
    r,g,b=c
    return 178<=r<=215 and r-g==23 and g-b==47

def grass(c):
    r,g,b=c
    return 127<=r<=175 and (g-r,g-b) in {(40,83),(17,64)}

def patch(base,archive,out):
    base,archive=(d.resolve(strict=True) for d in (base,archive))
    require(not out.exists() and not out.resolve().is_relative_to(base),"Use fresh isolated QA output")
    prior=json.loads(child(base,"blueberry-opening-source.json").read_bytes())
    require(prior["npc_transfers"]==4 and prior["requires_base_ending"] and prior["requires_kitakami_ending"] and
            not prior["campaign_installed"],"Expected the first Playable Blueberry gate")
    receipt=json.loads(child(base,"blueberry-terrain-receipt.json").read_bytes())
    index=json.loads(child(archive,"index.json").read_bytes())["maps"]
    owners=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    maps={}
    for mid,owner,ref in [
        (PLAZA,"central_plaza","58-praca-central-terario"),(COASTAL,"coastal_biome","60-terario-costeiro")
    ]:
        require([k for k,v in owners.items() if v["id"]==mid]==[f"paldea:sv:{owner}"],"Changed Blueberry owner")
        m,shape,cells=read_cells(child(base,f"Data/Map{mid}.rxdata").read_bytes())
        art,meta=crop(archive,index,f"exteriores/{ref}/mapa.png")
        require(shape==tuple(meta["tiles"]) and any(row["mapid"]==mid and row["sha256"]==meta["sha256"]
                    for row in receipt["maps"]),"Mismatch with previous approved Blueberry survey")
        maps[mid]=(m,deepcopy(m),shape,cells,art.convert("RGB"))
    classes=("sand","dry_road","dry_grass","tall_grass")
    habitat={name:[] for name in classes+("mixed_dry",)}
    excluded=[]
    for mid,(m,old,(w,h),cells,art) in maps.items():
        existing={(x,y) for y in range(h) for x in range(w) if cells[y*w+x]==385}
        entities={(e.attrs["@x"],e.attrs["@y"]) for e in old.attrs["@events"].values()}
        spots={at for mp,at,*_ in ACTORS.values() if mp==mid}
        require(not spots&entities,"New gate or teacher would overwrite an existing actor")
        if mid==COASTAL:
            scores={}
            for x in range(19,33):
                for y in range(39,49):
                    colors=samples(art,(x,y))
                    scores[x,y]=[sum(fn(v) for v in colors) for fn in (sand,path,grass,TALL.__contains__)]
            safe={LANDING,TEACHER,STANCE,RETURN}
            choices={xy for xy,row in scores.items() if sum(row)>=27}
            free=connected((choices|existing)-spots-entities,LANDING)
            require(LANDING in existing and STANCE in free and TEACHER in existing and len(free)==101 and
                    existing-spots-entities<=free,"The shoreline route cannot safely reach and exit class")
            for xy in sorted(free|spots):
                x,y=xy
                if any(abs(x-a)+abs(y-b)<2 for a,b in safe):
                    excluded.append([x,y])
                    continue
                row=scores[xy]
                key=next((name for name,n in zip(classes,row) if n>=28),"mixed_dry")
                habitat[key].append([x,y])
            require([len(habitat[key]) for key in classes]==[46,2,17,5] and
                    all(not (set(map(tuple,rows))&spots) for rows in habitat.values()),
                    "Classification changed after the reviewed shoreline survey")
        else:
            require(COAST_GATE not in existing and sum(v==(162,209,209) for v in samples(art,COAST_PATH))>=28,
                    "The northeast Blueberry ramp no longer meets the plaza floor")
            free=connected((existing|{COAST_PATH})-entities-spots,(30,19))
            require(COAST_PATH in free and existing-entities-spots<=free,"The new ramp severs the existing plaza route")
        for x,y in free-existing:
            i=y*w+x
            require(cells[i]==384 and cells[i+w*h]==cells[i+2*w*h]==0,"Terrain expansion overlaps an existing tile")
            cells[i]=385
        m.attrs["@data"]=RubyData("Table",struct.pack("<5I",3,w,h,3,len(cells))+struct.pack(f"<{len(cells)}H",*cells))
    assignments,table={},{}
    for key,(mid,at,stand,label,landing) in ACTORS.items():
        identity=f"Paldea: {label} [QA]"
        m=maps[mid][0]
        require(abs(at[0]-stand[0])+abs(at[1]-stand[1])==1,"The assigned actor is not adjacent")
        if landing:
            dest,x,y,face=landing
            p=event_page(warp=(dest,x,y))
            guard=f"PaldeaBlueberryCoastalClass.transfer?(@event_id,get_character(0),:{key})"
            p.attrs["@list"]=[command(*row) for row in [
                (111,0,[12,guard.encode("ascii")]),(201,1,[0,dest,x,y,face,0]),(412,0,[]),(0,0,[])]]
        else:
            p=event_page(sprite="PaldeaQACoastalInstructor",script="PaldeaBlueberryCoastalClass.teacher(@event_id,get_character(0))")
        require(p.attrs["@trigger"]==0 and not p.attrs["@through"],"Unexpected automatic event")
        eid=actor(m.attrs["@events"],at,identity.encode("ascii"),[p])
        assignments[key]={"mapid":mid,"event":eid,"stance":stand,"destination":landing}
        table[key]=(mid,stand,identity)

    shutil.copytree(base,out)
    for mid,(m,old,shape,cells,_) in maps.items():
        raw=serialize(m,EVENT_CLASSES)
        actual,actual_shape,actual_cells=read_cells(raw)
        require(actual_shape==shape and actual==m and actual_cells==cells and all(actual.attrs["@events"][k]==v
                for k,v in old.attrs["@events"].items()),"An earlier Blueberry NPC or portal changed")
        (out/f"Data/Map{mid}.rxdata").write_bytes(raw)
    graphic=out/"Graphics/Characters/PaldeaQACoastalInstructor.png"
    require(not graphic.exists(),"Existing teacher sprite would be overwritten")
    art=Image.new("RGBA",(112,144))
    for y in range(0,144,36):
        for x in range(0,112,28):
            d=ImageDraw.Draw(art)
            d.rounded_rectangle((x+6,y+2,x+21,y+22),6,fill="#433e49",outline="#292f41",width=2)
            d.rounded_rectangle((x+5,y+16,x+24,y+32),4,fill="#66618a",outline="#3a3d55",width=2)
            if y!=108:
                d.rectangle((x+10,y+7,x+18,y+17),fill="#d6a28c")
            d.rectangle((x+7,y+30,x+12,y+34),fill="#454259")
            d.rectangle((x+17,y+30,x+21,y+34),fill="#454259")
    art.save(graphic)
    script=child(out,"paldea-opening-starter.rb")
    before=script.read_text(encoding="utf-8")
    require("module PaldeaBlueberryOpening\n" in before and "module PaldeaBlueberryCoastalClass\n" not in before,
            "Wrong preceding Indigo disk runtime")
    declaration="BLUE_PALDEA_BB_COASTAL_LOCATIONS={\n"+",\n".join(
        f"  {key}:[{mid},[{xy[0]},{xy[1]}].freeze,{json.dumps(label)}.freeze].freeze"
        for key,(mid,xy,label) in table.items())+"\n}.freeze\n"
    script.write_text(before+"\n"+declaration+
        (ROOT/"qa/paldea_campaign/paldea_blueberry_coastal_class.rb").read_text(encoding="utf-8"),encoding="utf-8")
    subprocess.run(["ruby","-c",str(script)],check=True)
    require(all(f.read_bytes()==(out/"Data"/f.name).read_bytes() for f in (base/"Data").iterdir()
                if f.name not in {f"Map{mid}.rxdata" for mid in maps}),"Unrelated world data changed")
    (out/"blueberry-coastal-class-source.json").write_text(json.dumps({
        "actors":assignments,"mapid":COASTAL,"habitat_candidate_tiles":habitat,"safe_exclusions":excluded,
        "native_coastal_sha256":sha256((out/"Data/Map8083.rxdata").read_bytes()).hexdigest(),
        "habitat_registrations":0,"requires_new_local_alolan_capture":True,"engine_tested":False,"campaign_installed":False,
    },indent=2)+"\n",encoding="utf-8")
    print("PALDEA_APPROVED_BLUEBERRY_COASTAL_CLASS_STATIC_OK",len(assignments),[len(v) for v in habitat.values()],
          sha256((out/"Data/Map8083.rxdata").read_bytes()).hexdigest())

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("base","archive","out"):
        p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args()
    patch(a.base,a.archive,a.out)
