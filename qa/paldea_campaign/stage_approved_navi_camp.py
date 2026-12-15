"""Stage a reversible, approved-raster-derived Navi exterior camp for the physical Starfall events.

The approved Tagtree gate is the source. This cropped edge is a 2D camp
adaptation, not a separate approved interior nor a retail replica.
Only the local Tagtree round trip is wired. All other routes are untouched.
"""
import argparse
from copy import deepcopy
from pathlib import Path
import json
import zipfile

from PIL import Image
import stage_approved_navi_frontage as outpost
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import table,pack,loads,serialize,RubyObject
from mount_approved_player_home import connected
from mount_approved_treasure_south import pages
from build_johto_events import EVENT_CLASSES,event_page,ruby
from stage_approved_opening_art import child,require

MID=8060
REGION=8038
ORIGIN=(48,6)
SIZE=(15,10)
CAMP_FLOOR={(x,11) for x in range(51,61)}|{(x,12) for x in range(51,56)}
TO_CAMP=(55,11)
FROM_REGION=(55,12)
CAMP_ARRIVAL=(52,12)
CAMP_RETURN=(50,12)
BELL=(54,10)
BOSS=(59,10)
ACTORS=[
  ("camp_exit",1,CAMP_RETURN,(51,12)),
  ("bell",2,BELL,(54,11)),
  ("boss",3,BOSS,(59,11)),
]

def local(xy): return tuple(value-start for value,start in zip(xy,ORIGIN))
def heading(name): return f"Paldea: Starfall navi {name} [QA]"

def transfer_event(role, at, nid, target, arrival, direction):
    part=event_page(script="0",sprite="")
    def command(op, indent, *values):
        return ruby("RPG::EventCommand",code=op,indent=indent,parameters=list(values))
    script=f"PaldeaStarfall.on_camp_transfer?(@event_id, get_character(0), :{role}, :navi)"
    part.attrs["@list"]=[
        command(111,0,12,script.encode()),
        command(201,1,0,target,*arrival,direction,0),
        command(0,1),command(412,0),command(0,0)
    ]
    return ruby("RPG::Event",id=nid,name=heading(role).encode(),x=at[0],y=at[1],pages=[part])

def member(raw, key):
    obj=loads(raw)
    require(obj.attrs["@events"].get(key) is not None,"A required actor or native transfer was lost")
    return obj.attrs["@events"][key].attrs

def stage(frontage, approved, out):
    frontage,approved=(x.resolve(strict=True) for x in (frontage,approved))
    require(not out.exists(),"Expected fresh Navi camp source output")
    prior=json.loads(child(frontage,"navifrontage-source.json").read_bytes())
    require(prior["mapid"]==REGION and prior["reserved_base_mapid"]==MID and
            prior["base_portal_open"]==False and prior["art_unchanged"]==True,"Wrong Navi frontage stage")
    raw=child(approved,outpost.ART).read_bytes()
    require(outpost.hash_of(raw)==outpost.ART_SHA,"Wrong approved Tagtree artwork")
    with Image.open(child(approved,outpost.ART)) as source:
        whole=source.convert("RGBA")
    rgb=whole.convert("RGB")
    require(all(outpost.surface(rgb,p) for p in CAMP_FLOOR|{CAMP_RETURN,TO_CAMP,BELL,BOSS}),
            "Navi camp footprint contains non-dry cells")
    require(CAMP_FLOOR==connected(CAMP_FLOOR,CAMP_ARRIVAL) and
            all(stance in CAMP_FLOOR and xy not in CAMP_FLOOR and
                sum(abs(p-q) for p,q in zip(xy,stance))==1 for _,_,xy,stance in ACTORS),
            "A camp event or exit is not adjacent to its own reachable dry approach")
    input_=child(frontage,f"Data/Map{REGION}.rxdata").read_bytes()
    require(outpost.hash_of(input_)==prior["files"][f"Data/Map{REGION}.rxdata"],"Frontage signature changed")
    m,shape,geometry=read_cells(input_)
    old=deepcopy(m.attrs["@events"])
    require(FROM_REGION in outpost.PATH and TO_CAMP not in outpost.PATH and shape==(67,49) and
            set(old)=={1} and (old[1].attrs["@x"],old[1].attrs["@y"])==outpost.AT,
            "Approach topology or pre-existing event changed")
    m.attrs["@events"][2]=transfer_event("camp_door",TO_CAMP,2,MID,local(CAMP_ARRIVAL),8)
    entrance_bytes=serialize(m,EVENT_CLASSES)
    check,shape2,geometry2=read_cells(entrance_bytes)
    require(shape2==shape and geometry2==geometry and check.attrs["@events"][1]==old[1],
            "Navi entrance changed approved terrain or guard")
    infos=loads(child(frontage,"Data/MapInfos.rxdata").read_bytes())
    tiles=loads(child(frontage,"Data/Tilesets.rxdata").read_bytes())
    require(MID not in infos and REGION in infos,"Reserved MapID collision")
    infos0,tiles0=deepcopy(infos),deepcopy(tiles)
    name=f"PaldeaApprovedGeometry{MID}"
    slot=len(tiles)
    tile=deepcopy(tiles[1])
    tile.attrs.update({"@id":slot,"@name":name.encode(),"@tileset_name":name.encode(),
       "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b"",
       "@passages":table([15]*385+[0]),"@priorities":table([0]*386),"@terrain_tags":table([0]*386)})
    tiles.append(tile)
    infos[MID]=RubyObject("RPG::MapInfo",{"@name":"Acampamento Navi [QA]".encode(),
       "@order":max(x.attrs["@order"] for x in infos.values())+1,"@parent_id":0,
       "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    w,h=SIZE
    floor={local(xy) for xy in CAMP_FLOOR}
    layers=[[385 if (x,y) in floor else 384 for y in range(h) for x in range(w)],[0]*(w*h),[0]*(w*h)]
    camp=loads(pack({"width":w,"height":h},slot,layers))
    rows=[["camp_door","navi",REGION,2,list(TO_CAMP),heading("camp_door")]]
    for role,n,xy,_ in ACTORS:
        at=local(xy)
        if role=="camp_exit":
            ev=transfer_event(role,at,n,REGION,FROM_REGION,2)
        else:
            # The bell console is on the authored gate art, and the boss is
            # represented by an available Team Star actor in this QA build.
            sprite=outpost.SPRITE if role=="boss" else ""
            part=event_page(script=f"PaldeaStarfall.on_event(@event_id, get_character(0), :{role}, :navi)",sprite=sprite)
            part.attrs["@graphic"].attrs["@direction"]=2
            ev=ruby("RPG::Event",id=n,name=heading(role).encode(),x=at[0],y=at[1],pages=[part])
        camp.attrs["@events"][n]=ev
        rows.append([role,"navi",MID,n,list(at),heading(role)])
    camp_bytes=serialize(camp,EVENT_CLASSES)
    check,checked_shape,cells=read_cells(camp_bytes)
    require(check==camp and checked_shape==SIZE and cells==sum(layers,[]) and
            not camp.attrs["@encounter_list"],"Unexpected map or random encounters in the camp")
    for data,eid,dest,xy in ((entrance_bytes,2,MID,local(CAMP_ARRIVAL)),(camp_bytes,1,REGION,FROM_REGION)):
        ops=[r.attrs for r in member(data,eid)["@pages"][0].attrs["@list"]]
        require([r["@code"] for r in ops]==[111,201,0,412,0] and
                ops[0]["@parameters"][0]==12 and ops[1]["@indent"]==1 and
                ops[1]["@parameters"][1:4]==[dest,*xy],"Unconditional or incorrect transfer")
    ni,nt=serialize(infos),serialize(tiles)
    require(loads(ni)==infos and loads(nt)==tiles and tiles[:-1]==tiles0 and
            {k:v for k,v in infos.items() if k!=MID}==infos0,"Unrelated regional metadata changed")
    data=out/"Data"
    data.mkdir(parents=True)
    (data/f"Map{MID}.rxdata").write_bytes(camp_bytes)
    (data/f"Map{REGION}.rxdata").write_bytes(entrance_bytes)
    (data/"MapInfos.rxdata").write_bytes(ni)
    (data/"Tilesets.rxdata").write_bytes(nt)
    ox,oy=ORIGIN
    crop=whole.crop((32*ox,32*oy,32*(ox+w),32*(oy+h)))
    pictures=out/"Graphics/Pictures"/f"PaldeaApproved{MID}"
    pictures.parent.mkdir(parents=True)
    boxes=pages(crop,pictures)
    sheet=out/"Graphics/Tilesets"/(name+".png")
    sheet.parent.mkdir(parents=True)
    Image.new("RGBA",(256,32)).save(sheet)
    (out/"navi-camp-raster-fragment.rb").write_text(f"{MID}=>{json.dumps([w,h,boxes])}\n",encoding="utf8")
    binding=json.dumps(rows).replace('"camp_door"',":camp_door").replace('"camp_exit"',":camp_exit").replace('"bell"',":bell").replace('"boss"',":boss").replace('"navi"',":navi")
    (out/"navi-camp-binding.rb").write_text(f"PaldeaStarfall.bind!({binding}, append:true)\n",encoding="utf8")
    files={p.relative_to(out).as_posix():outpost.hash_of(p.read_bytes()) for p in out.rglob("*") if p.is_file()}
    (out/"navi-camp-source.json").write_text(json.dumps({"qa_only":True,"engine_tested":False,
        "mapid":MID,"derived_crop":ORIGIN+SIZE,"source_sha256":outpost.ART_SHA,"dry_cells":len(floor),
        "temporary_overworld_boss_graphic":True,"ingress":False,"local_guarded_round_trip":True,
        "input_frontage_sha256":outpost.hash_of(input_),"roles":rows,"files":files},indent=2)+"\n",encoding="utf8")
    print("PALDEA_STARFALL_NAVI_CAMP_STATIC_OK",MID,len(floor),len(rows))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("frontage","approved","out"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    stage(a.frontage,a.approved,a.out)
