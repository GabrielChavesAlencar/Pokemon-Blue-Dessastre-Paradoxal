"""Stage a reversible, approved-raster-derived Caph exterior camp for the physical Starfall events.

The approved North2 gate is the source. This approved southern frontage crop is a 2D camp
adaptation, not a separate approved interior nor a retail replica.
Only the local North2 round trip is wired. All other routes are untouched.
"""
import argparse
from copy import deepcopy
from pathlib import Path
import json

from PIL import Image
import stage_approved_caph_frontage as outpost
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import table,pack,loads,serialize,RubyObject
from mount_approved_player_home import connected
from mount_approved_treasure_south import pages
from build_johto_events import EVENT_CLASSES,event_page,ruby
from stage_approved_opening_art import child,require

MID=8062
REGION=8025
ORIGIN=(51,13)
SIZE=(15,10)
# North 2's compound sits on the shore. Only the signed mainland side is walkable.
# The threshold and bell on the facade itself are interactable, never passable.
CAMP_FLOOR={(x,19) for x in range(53,60)}|{(x,20) for x in (53,54,55,57,58)}
APPROACH=[(55,15),(55,16),(55,17),(55,18),(55,19),(56,19),(57,19),(58,19),(59,19)]
TO_CAMP=(59,18)
FROM_REGION=(59,19)
CAMP_ARRIVAL=(59,19)
CAMP_RETURN=(59,18)
BELL=(58,18)
BOSS=(56,20)
ACTORS=[
  ("camp_exit",1,CAMP_RETURN,(59,19)),
  ("bell",2,BELL,(58,19)),
  ("boss",3,BOSS,(56,19)),
]

def local(xy): return tuple(value-start for value,start in zip(xy,ORIGIN))
def heading(name): return f"Paldea: Starfall caph {name} [QA]"

def transfer_event(role, at, nid, target, arrival, direction):
    part=event_page(script="0",sprite="")
    def command(op, indent, *values):
        return ruby("RPG::EventCommand",code=op,indent=indent,parameters=list(values))
    script=f"PaldeaStarfall.on_camp_transfer?(@event_id, get_character(0), :{role}, :caph)"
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
    require(not out.exists(),"Expected fresh Caph camp source output")
    prior=json.loads(child(frontage,"caphfrontage-source.json").read_bytes())
    require(prior["mapid"]==REGION and prior["reserved_base_mapid"]==MID and
            prior["base_portal_open"]==False and prior["art_unchanged"]==True,"Wrong Caph frontage stage")
    raw=child(approved,outpost.ART).read_bytes()
    require(outpost.hash_of(raw)==outpost.ART_SHA,"Wrong approved North2 artwork")
    with Image.open(child(approved,outpost.ART)) as source:
        whole=source.convert("RGBA")
    rgb=whole.convert("RGB")
    require(all(outpost.surface(rgb,p) for p in CAMP_FLOOR|set(APPROACH)|{BOSS}),
            "Caph camp footprint contains non-dry cells")
    for x,y in {CAMP_RETURN,BELL}:
        colors=list(rgb.crop((x*32,y*32,(x+1)*32,(y+1)*32)).getdata())
        require(colors.count((173,147,109))>=180,"The Caph facade actor is not on the drawn compound")
    require(APPROACH[0]==outpost.PLAYER and APPROACH[-1]==FROM_REGION and
            all(sum(abs(p-q) for p,q in zip(a,b))==1 for a,b in zip(APPROACH,APPROACH[1:])),
            "The Caph approach is not a continuous path from its owned guard")
    require(CAMP_FLOOR==connected(CAMP_FLOOR,CAMP_ARRIVAL) and
            all(stance in CAMP_FLOOR and xy not in CAMP_FLOOR and
                sum(abs(p-q) for p,q in zip(xy,stance))==1 for _,_,xy,stance in ACTORS),
            "A camp event or exit is not adjacent to its own reachable dry approach")
    input_=child(frontage,f"Data/Map{REGION}.rxdata").read_bytes()
    require(outpost.hash_of(input_)==prior["files"][f"Data/Map{REGION}.rxdata"],"Frontage signature changed")
    m,shape,geometry=read_cells(input_)
    old=deepcopy(m.attrs["@events"])
    w0,h0=shape
    original_floor={(i%w0,i//w0) for i,n in enumerate(geometry[:w0*h0]) if n==385}
    require(shape==(72,49) and len(original_floor)==prior["approach_cells"] and
            outpost.PLAYER in original_floor and set(APPROACH[1:]).isdisjoint(original_floor) and
            TO_CAMP not in original_floor and set(old)=={1} and
            (old[1].attrs["@x"],old[1].attrs["@y"])==outpost.AT,
            "Approach topology or pre-existing event changed")
    extended=geometry.copy()
    for x,y in APPROACH[1:]:
        require(extended[y*w0+x]==384,"Expected an unopened tile on the Caph approach")
        extended[y*w0+x]=385
    m.attrs["@data"]=loads(pack({"width":w0,"height":h0},m.attrs["@tileset_id"],
                                [extended[i:i+w0*h0] for i in range(0,len(extended),w0*h0)])).attrs["@data"]
    require((original_floor|set(APPROACH))==connected(original_floor|set(APPROACH),outpost.ANCHOR),
            "The southern Caph approach does not reach the regional guard")
    m.attrs["@events"][2]=transfer_event("camp_door",TO_CAMP,2,MID,local(CAMP_ARRIVAL),8)
    entrance_bytes=serialize(m,EVENT_CLASSES)
    check,shape2,geometry2=read_cells(entrance_bytes)
    require(shape2==shape and geometry2==extended and check.attrs["@events"][1]==old[1],
            "Caph entrance changed an unsigned tile or the guard")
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
    infos[MID]=RubyObject("RPG::MapInfo",{"@name":"Acampamento Caph [QA]".encode(),
       "@order":max(x.attrs["@order"] for x in infos.values())+1,"@parent_id":0,
       "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    w,h=SIZE
    floor={local(xy) for xy in CAMP_FLOOR}
    layers=[[385 if (x,y) in floor else 384 for y in range(h) for x in range(w)],[0]*(w*h),[0]*(w*h)]
    camp=loads(pack({"width":w,"height":h},slot,layers))
    rows=[["camp_door","caph",REGION,2,list(TO_CAMP),heading("camp_door")]]
    for role,n,xy,_ in ACTORS:
        at=local(xy)
        if role=="camp_exit":
            ev=transfer_event(role,at,n,REGION,FROM_REGION,2)
        else:
            # The bell console is on the authored gate art, and the boss is
            # represented by an available Team Star actor in this QA build.
            sprite=outpost.SPRITE if role=="boss" else ""
            part=event_page(script=f"PaldeaStarfall.on_event(@event_id, get_character(0), :{role}, :caph)",sprite=sprite)
            part.attrs["@graphic"].attrs["@direction"]=2
            ev=ruby("RPG::Event",id=n,name=heading(role).encode(),x=at[0],y=at[1],pages=[part])
        camp.attrs["@events"][n]=ev
        rows.append([role,"caph",MID,n,list(at),heading(role)])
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
    (out/"caph-camp-raster-fragment.rb").write_text(f"{MID}=>{json.dumps([w,h,boxes])}\n",encoding="utf8")
    binding=json.dumps(rows).replace('"camp_door"',":camp_door").replace('"camp_exit"',":camp_exit").replace('"bell"',":bell").replace('"boss"',":boss").replace('"caph"',":caph")
    (out/"caph-camp-binding.rb").write_text(f"PaldeaStarfall.bind!({binding}, append:true)\n",encoding="utf8")
    files={p.relative_to(out).as_posix():outpost.hash_of(p.read_bytes()) for p in out.rglob("*") if p.is_file()}
    (out/"caph-camp-source.json").write_text(json.dumps({"qa_only":True,"engine_tested":False,
        "mapid":MID,"derived_crop":ORIGIN+SIZE,"source_sha256":outpost.ART_SHA,"dry_cells":len(floor),
        "temporary_overworld_boss_graphic":True,"global_ingress":False,"local_guarded_round_trip":True,
        "exterior_signed_extension_cells":len(APPROACH)-1,"same_approved_raster":True,
        "input_frontage_sha256":outpost.hash_of(input_),"roles":rows,"files":files},indent=2)+"\n",encoding="utf8")
    print("PALDEA_STARFALL_CAPH_CAMP_STATIC_OK",MID,len(floor),len(rows))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("frontage","approved","out"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    stage(a.frontage,a.approved,a.out)
