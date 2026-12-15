"""Mount a signed Caph gate approach and its genuine guard on the approved Província Norte 2 exterior.

The real enclosed base art is not in the archive. Map8062 is never allocated
or entered here; this work cannot emit a barrage/boss/ending flag.
"""
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import argparse
import json

from PIL import Image
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT,table,pack,loads,serialize,RubyObject
from mount_approved_gym_towns import reviewed
from mount_approved_east_north_provinces import SITES
from mount_approved_player_home import connected
from mount_approved_treasure_south import pages
from build_johto_events import EVENT_CLASSES,event_page,ruby
from stage_approved_opening_art import child,require

MID=8025
ART="exteriores/26-paldea-north-area-2/mapa.png"
ART_SHA="44fa2bf1569fc436825fa04c3ad4d719ebcafa1f7a70974a7f153ec26b36547f"
SPRITE="trainer_PALDEA_QA_STAR_M"
SPRITE_SHA="c1f28227e8687f44c685c6679bee1fa08a1729c0450d8205445f3205e3a1bc06"
VIOLET_SHA="58c708df549cac75b13603e25b14fb090158cf0425d7c52fdffe59abe0ea373e"
ANCHOR=(36,9)
AT=(55,14)
PLAYER=(55,15)
DOOR=(58,16)
PATH=((54,15),PLAYER)

def hash_of(data): return sha256(data).hexdigest()

def surface(art,xy):
    x,y=xy
    px,py=x*32,y*32
    whole=list(art.crop((px,py,px+32,py+32)).getdata())
    core=list(art.crop((px+8,py+8,px+24,py+24)).getdata())
    # Authored light road and green/brown banks only; never shoreline
    # aqua, water or mountain walls. Coordinates remain individually reviewed.
    def dry(c):
        r,g,b=c
        return (r>=132 and 100<=g<=187 and 75<=b<=125 and b<g-12
                and c not in {(173,147,109),(225,189,110)})
    return sum(dry(c) for c in whole)>=550 and sum(dry(c) for c in core)>=150

def stage(stock,approved,sprite_bundle,out):
    stock,approved=(x.resolve(strict=True) for x in (stock,approved))
    require(not out.exists(),"Expected fresh Província Norte 2 source output")
    registry=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for map_id,name in ((8025,"province_14"),(8062,"caph_base")):
        key="paldea:sv:"+name
        require([k for k,v in registry.items() if v["id"]==map_id]==[key] and
                registry[key]["owner"]=="paldea","Starfall reserved MapID owner drift")
    idx=json.loads(child(approved,"index.json").read_bytes())["maps"]
    meta,=[f for row in idx if row["status"]=="aprovado-visual" for f in row["files"] if f["file"]==ART]
    raw=child(approved,ART).read_bytes()
    require(hash_of(raw)==meta["sha256"]==ART_SHA and meta["tiles"]==[72,49],"Approved signed Província Norte 2 art changed")
    with Image.open(BytesIO(raw)) as src:
        image=src.convert("RGBA")
        art=src.convert("RGB")
    require(surface(art,AT) and surface(art,PLAYER) and
            sum(c==(173,147,109) for c in art.crop((32*DOOR[0],32*DOOR[1],
                                            32*(DOOR[0]+1),32*(DOOR[1]+1))).getdata())>=400,
            "The actual drawn compound frontage changed")
    _,_,_,_,spec=next(r for r in SITES if r[0]==MID)
    existing=reviewed(image,spec)
    require(len(existing)==28 and PATH[0] in existing and PATH[-1]==PLAYER and
            all(abs(x-u)+abs(y-v)==1 for (x,y),(u,v) in zip(PATH,PATH[1:])) and
            all(surface(art,p) for p in PATH),"Approach crosses an unsigned surface")
    floor=existing|set(PATH)
    require(floor==connected(floor,ANCHOR) and AT not in floor and DOOR not in floor and len(floor)>len(existing),
            "Caph gate is disconnected or another area opened")
    with __import__("zipfile").ZipFile(sprite_bundle) as z:
        require(hash_of(sprite_bundle.read_bytes())==VIOLET_SHA,"Exact verified character source required")
        sprite=z.read(f"Graphics/Characters/{SPRITE}.png")
    require(hash_of(sprite)==SPRITE_SHA,"Approved Team Star character graphic changed")
    infos=loads(child(stock,"Data/MapInfos.rxdata").read_bytes())
    tiles=loads(child(stock,"Data/Tilesets.rxdata").read_bytes())
    require(MID not in infos and 8062 not in infos,"Província Norte 2 or its sealed base already in stock")
    i0,t0=deepcopy(infos),deepcopy(tiles)
    name=f"PaldeaApprovedGeometry{MID}"
    tile=deepcopy(tiles[1])
    slot=len(tiles)
    tile.attrs.update({"@id":slot,"@name":name.encode(),"@tileset_name":name.encode(),
       "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b"",
       "@passages":table([15]*385+[0]),"@priorities":table([0]*386),"@terrain_tags":table([0]*386)})
    tiles.append(tile)
    infos[MID]=RubyObject("RPG::MapInfo",{"@name":"Província Norte 2 [QA]".encode(),
       "@order":max(x.attrs["@order"] for x in infos.values())+1,"@parent_id":0,
       "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    w,h=72,49
    layers=[[385 if (x,y) in floor else 384 for y in range(h) for x in range(w)],[0]*(w*h),[0]*(w*h)]
    native=loads(pack({"width":w,"height":h},slot,layers))
    key="Paldea: Starfall caph guard [QA]"
    p=event_page(script="PaldeaStarfall.on_event(@event_id, get_character(0), :guard, :caph)",sprite=SPRITE)
    p.attrs["@graphic"].attrs["@direction"]=2
    native.attrs["@events"][1]=ruby("RPG::Event",id=1,name=key.encode(),x=AT[0],y=AT[1],pages=[p])
    result=serialize(native,EVENT_CLASSES)
    obj,shape,cells=read_cells(result)
    require(obj==native and shape==(w,h) and cells==sum(layers,[]) and not obj.attrs["@encounter_list"] and
            tiles[:-1]==t0 and {i:v for i,v in infos.items() if i!=MID}==i0,"Unrelated records changed")
    out.mkdir(parents=True)
    data=out/"Data"
    data.mkdir()
    (data/"Map8025.rxdata").write_bytes(result)
    (data/"MapInfos.rxdata").write_bytes(serialize(infos))
    (data/"Tilesets.rxdata").write_bytes(serialize(tiles))
    pic=out/"Graphics/Pictures"/f"PaldeaApproved{MID}"
    pic.parent.mkdir(parents=True)
    boxes=pages(image,pic)
    sheet=out/"Graphics/Tilesets"/(name+".png")
    sheet.parent.mkdir(parents=True)
    Image.new("RGBA",(256,32)).save(sheet)
    actor_sprite=out/"Graphics/Characters"/(SPRITE+".png")
    actor_sprite.parent.mkdir(parents=True)
    actor_sprite.write_bytes(sprite)
    # Both are fragments, intended for compilation into the composed candidate.
    # Caller must append MapInfo/Tilesets by owner, never overwrite their full files.
    (out/"caphfrontage-raster-fragment.rb").write_text(f"{MID}=>{json.dumps([w,h,boxes])}\n",encoding="utf8")
    (out/"caphfrontage-binding.rb").write_text(
        "PaldeaStarfall.bind!([[:guard,:caph,8025,1,[55,14],"+
        json.dumps(key)+"]], append:true)\n",encoding="utf8")
    result_files={p.relative_to(out).as_posix():hash_of(p.read_bytes()) for p in out.rglob("*") if p.is_file()}
    (out/"caphfrontage-source.json").write_text(json.dumps({"qa_only":True,"engine_tested":False,
        "mapid":MID,"reserved_base_mapid":8062,"base_portal_open":False,"badge_available":False,
        "art_unchanged":True,"original_cells":len(existing),"approach_cells":len(floor),
        "east_extension_cells":len(floor-existing),"guard":AT,"stance":PLAYER,
        "from_native_approach":ANCHOR,"no_intermap_ingress":True,"files":result_files},indent=2)+"\n",encoding="utf8")
    print("PALDEA_STARFALL_CAPH_FRONTAGE_SIGNED_STATIC_OK",len(floor),len(floor-existing),len(PATH))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("stock","approved","sprite_bundle","out"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    stage(a.stock,a.approved,a.sprite_bundle,a.out)
