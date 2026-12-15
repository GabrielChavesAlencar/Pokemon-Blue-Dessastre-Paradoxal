"""Mount a signed Navi gate approach and its genuine guard on the approved Tagtree exterior.

The real enclosed base art is not in the archive. Map8060 is never allocated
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
from mount_approved_lake_forest_caves import SITES
from mount_approved_player_home import connected
from mount_approved_treasure_south import pages
from build_johto_events import EVENT_CLASSES,event_page,ruby
from stage_approved_opening_art import child,require

MID=8038
ART="exteriores/35-bosque-tagtree/mapa.png"
ART_SHA="bbd0677305cdf7df8c14023afe970305c1b6849470d59279118b774abca781e6"
SPRITE="trainer_PALDEA_QA_STAR_M"
SPRITE_SHA="c1f28227e8687f44c685c6679bee1fa08a1729c0450d8205445f3205e3a1bc06"
VIOLET_SHA="58c708df549cac75b13603e25b14fb090158cf0425d7c52fdffe59abe0ea373e"
ANCHOR=(20,33)
AT=(56,11)
PLAYER=(56,12)
DOOR=(56,9)
# Only the existing drawn trail and deck, never an inferred connection.
PATH=(
 (33,28),(33,27),(33,26),(34,26),(35,26),(35,25),(35,24),(35,23),
 (35,22),(35,21),(35,20),(36,20),(37,20),(38,20),(39,20),(39,19),
 (40,19),(40,18),(41,18),(42,18),(43,18),(44,18),(45,18),(46,18),
 (46,17),(47,17),(47,16),(47,15),(48,15),(48,14),(49,14),(49,13),
 (50,13),(51,13),(51,12),(52,12),(53,12),(54,12),(55,12),(56,12),
)
DRY={(168,151,115),(168,148,116)}
WOOD={(170,121,91)}

def hash_of(data): return sha256(data).hexdigest()

def surface(art,xy):
    x,y=xy
    deck=33<=x<=35 and 21<=y<=26
    palette=WOOD if deck else DRY
    px,py=x*32,y*32
    whole=list(art.crop((px,py,px+32,py+32)).getdata())
    core=list(art.crop((px+8,py+8,px+24,py+24)).getdata())
    wet=lambda rgb: rgb[2]>rgb[1]>rgb[0]+22
    return sum(c in palette for c in whole)>=575 and \
           sum(c in palette for c in core)>=160 and \
           not any(wet(c) for c in core)

def stage(stock,approved,sprite_bundle,out):
    stock,approved=(x.resolve(strict=True) for x in (stock,approved))
    require(not out.exists(),"Expected fresh Tagtree source output")
    registry=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    for map_id,name in ((8038,"tagtree_thicket"),(8060,"navi_base")):
        key="paldea:sv:"+name
        require([k for k,v in registry.items() if v["id"]==map_id]==[key] and
                registry[key]["owner"]=="paldea","Starfall reserved MapID owner drift")
    idx=json.loads(child(approved,"index.json").read_bytes())["maps"]
    meta,=[f for row in idx if row["status"]=="aprovado-visual" for f in row["files"] if f["file"]==ART]
    raw=child(approved,ART).read_bytes()
    require(hash_of(raw)==meta["sha256"]==ART_SHA and meta["tiles"]==[67,49],"Approved signed Tagtree art changed")
    with Image.open(BytesIO(raw)) as src:
        image=src.convert("RGBA")
        art=src.convert("RGB")
    require(surface(art,AT) and surface(art,PLAYER) and
            sum(c==(78,74,88) for c in art.crop((32*DOOR[0],32*DOOR[1],
                                            32*(DOOR[0]+1),32*(DOOR[1]+1))).getdata())>=900,
            "The actual drawn compound gate or dry frontage changed")
    _,_,_,_,spec=next(r for r in SITES if r[0]==MID)
    existing=reviewed(image,spec)
    require(len(existing)==39 and PATH[0] in existing and PATH[-1]==PLAYER and
            all(abs(x-u)+abs(y-v)==1 for (x,y),(u,v) in zip(PATH,PATH[1:])) and
            all(surface(art,p) for p in PATH),"Bridge crosses an unsigned surface")
    floor=existing|set(PATH)
    require(floor==connected(floor,ANCHOR) and AT not in floor and DOOR not in floor and len(floor)>len(existing),
            "Navi gate is disconnected or another area opened")
    with __import__("zipfile").ZipFile(sprite_bundle) as z:
        require(hash_of(sprite_bundle.read_bytes())==VIOLET_SHA,"Exact verified character source required")
        sprite=z.read(f"Graphics/Characters/{SPRITE}.png")
    require(hash_of(sprite)==SPRITE_SHA,"Approved Team Star character graphic changed")
    infos=loads(child(stock,"Data/MapInfos.rxdata").read_bytes())
    tiles=loads(child(stock,"Data/Tilesets.rxdata").read_bytes())
    require(MID not in infos and 8060 not in infos,"Tagtree or its sealed base already in stock")
    i0,t0=deepcopy(infos),deepcopy(tiles)
    name=f"PaldeaApprovedGeometry{MID}"
    tile=deepcopy(tiles[1])
    slot=len(tiles)
    tile.attrs.update({"@id":slot,"@name":name.encode(),"@tileset_name":name.encode(),
       "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b"",
       "@passages":table([15]*385+[0]),"@priorities":table([0]*386),"@terrain_tags":table([0]*386)})
    tiles.append(tile)
    infos[MID]=RubyObject("RPG::MapInfo",{"@name":"Bosque Tagtree [QA]".encode(),
       "@order":max(x.attrs["@order"] for x in infos.values())+1,"@parent_id":0,
       "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    w,h=67,49
    layers=[[385 if (x,y) in floor else 384 for y in range(h) for x in range(w)],[0]*(w*h),[0]*(w*h)]
    native=loads(pack({"width":w,"height":h},slot,layers))
    key="Paldea: Starfall navi guard [QA]"
    p=event_page(script="PaldeaStarfall.on_event(@event_id, get_character(0), :guard, :navi)",sprite=SPRITE)
    p.attrs["@graphic"].attrs["@direction"]=2
    native.attrs["@events"][1]=ruby("RPG::Event",id=1,name=key.encode(),x=AT[0],y=AT[1],pages=[p])
    result=serialize(native,EVENT_CLASSES)
    obj,shape,cells=read_cells(result)
    require(obj==native and shape==(w,h) and cells==sum(layers,[]) and not obj.attrs["@encounter_list"] and
            tiles[:-1]==t0 and {i:v for i,v in infos.items() if i!=MID}==i0,"Unrelated records changed")
    out.mkdir(parents=True)
    data=out/"Data"
    data.mkdir()
    (data/"Map8038.rxdata").write_bytes(result)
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
    (out/"navifrontage-raster-fragment.rb").write_text(f"{MID}=>{json.dumps([w,h,boxes])}\n",encoding="utf8")
    (out/"navifrontage-binding.rb").write_text(
        "PaldeaStarfall.bind!([[:guard,:navi,8038,1,[56,11],"+
        json.dumps(key)+"]], append:true)\n",encoding="utf8")
    result_files={p.relative_to(out).as_posix():hash_of(p.read_bytes()) for p in out.rglob("*") if p.is_file()}
    (out/"navifrontage-source.json").write_text(json.dumps({"qa_only":True,"engine_tested":False,
        "mapid":MID,"reserved_base_mapid":8060,"base_portal_open":False,"badge_available":False,
        "art_unchanged":True,"original_cells":len(existing),"approach_cells":len(floor),
        "bridge_cells":sum(33<=x<=35 and 21<=y<=26 for x,y in PATH),"guard":AT,"stance":PLAYER,
        "from_native_approach":ANCHOR,"no_intermap_ingress":True,"files":result_files},indent=2)+"\n",encoding="utf8")
    print("PALDEA_STARFALL_NAVI_FRONTAGE_SIGNED_STATIC_OK",len(floor),len(floor-existing),len(PATH))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("stock","approved","sprite_bundle","out"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    stage(a.stock,a.approved,a.sprite_bundle,a.out)
