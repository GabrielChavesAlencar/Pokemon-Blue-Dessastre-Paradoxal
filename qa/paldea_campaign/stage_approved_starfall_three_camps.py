"""Compile three local guarded Starfall camps from the approved province exteriors.

Each camp is a 2D crop, not an authentic interior. The source does not connect
these QA compounds to campaign-wide roads or change the other provinces. A dry
foreground isolated by water/terrain is not turned into a corridor.
"""
from copy import deepcopy
from pathlib import Path
import argparse
import json
import zipfile

from PIL import Image
from build_johto_events import EVENT_CLASSES, event_page, ruby
from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import ROOT, RubyObject, loads, pack, serialize, table
from mount_approved_east_north_provinces import SITES as EAST
from mount_approved_south_west_provinces import SITES as WEST
from mount_approved_gym_towns import crop, reviewed
from mount_approved_player_home import connected
from mount_approved_treasure_south import pages
from stage_approved_caph_frontage import SPRITE, SPRITE_SHA, VIOLET_SHA, hash_of
from stage_approved_opening_art import child, require

# Coordinates are in the approved province art, including those later
# projected onto the local camp crop. No auto-flood-fill paints new land.
LAYOUTS={
    "segin":dict(region=8018,mid=8058,owner="segin_base",
        sha="a94f354cff3f4ad89b7e0bb9e2e0c7e1086c1b0b9fd594229943254354c04654",
        grid=(109,81),crop=(71,9,13,9),guard=(75,14),guard_face=(75,15),
        door=(76,13),door_face=(76,14),bell=(77,13),bell_face=(77,14),
        boss=(78,15),boss_face=(78,14),
        frontage={(x,14) for x in (73,74,76,77,78,79)}|{(x,15) for x in range(73,81)},
        floor={(x,14) for x in range(74,80)}|{(x,15) for x in (74,75,76,77,79,80)}),
    "schedar":dict(region=8021,mid=8059,owner="schedar_base",
        sha="4dde7ff2a56e29b134967ea74add58f90a94d6eda1d6810b176f21d86c5f43b9",
        grid=(96,52),crop=(26,22,12,12),guard=(33,29),guard_face=(34,29),
        door=(33,27),door_face=(33,28),bell=(34,27),bell_face=(34,28),
        boss=(35,31),boss_face=(34,31),
        frontage={(33,28),(34,28),(34,29),(34,30),(34,31),(35,31)},
        floor={(33,28),(34,28),(33,29),(34,29),(34,30),(34,31)}),
    "ruchbah":dict(region=8026,mid=8061,owner="ruchbah_base",
        sha="a6975c735b016c618d774a3ea11aabfa964bf9874dda9961045d6b91531a993c",
        grid=(48,43),crop=(21,7,9,8),guard=(27,12),guard_face=(26,12),
        door=(25,11),door_face=(25,12),bell=(26,11),bell_face=(26,12),
        boss=(27,12),boss_face=(26,12),
        frontage={(25,12),(26,12)},
        floor={(25,12),(26,12)}),
}
ROAD={(198,171,114),(145,125,88),(181,155,104)}
WATER={(81,159,160),(99,173,166),(122,191,170)}
FACADE=(173,147,109)

def dry(im,xy):
    x,y=xy
    pix=list(im.crop((32*x,32*y,32*(x+1),32*(y+1))).getdata())
    def land(c):
        r,g,b=c
        return c in ROAD or (130<=r<=170 and 151<=g<=186 and 70<=b<=120 and g>=r-8 and g-b>=43)
    return (sum(map(land,pix))>=780 and
           sum(land(pix[j*32+i]) for j in range(8,24) for i in range(8,24))>=200 and
           WATER.isdisjoint(pix))

def adjacent(a,b): return sum(abs(x-y) for x,y in zip(a,b))==1
def label(role,crew): return f"Paldea: Starfall {crew} {role} [QA]"

def event(crew,role,ident,loc,transfer=None):
    args=f"@event_id, get_character(0), :{role}, :{crew}"
    page=event_page(script="0" if transfer else f"PaldeaStarfall.on_event({args})",
                    sprite=SPRITE if role in ("guard","boss") else "")
    page.attrs["@graphic"].attrs["@direction"]=2
    if transfer:
        mapid,xy,facing=transfer
        def command(op, indent, *values):
            return ruby("RPG::EventCommand",code=op,indent=indent,parameters=list(values))
        page.attrs["@list"]=[
            command(111,0,12,f"PaldeaStarfall.on_camp_transfer?({args})".encode()),
            command(201,1,0,mapid,*xy,facing,0),
            command(0,1),command(412,0),command(0,0)]
    return ruby("RPG::Event",id=ident,name=label(role,crew).encode(),x=loc[0],y=loc[1],pages=[page])

def make_map(crew,mid,title,im,floor,actors,infos,tiles,out,bindings,rasters):
    w,h=(n//32 for n in im.size)
    require(not any(x in (0,w-1) or y in (0,h-1) for x,y in floor),"A foreign map edge became passable")
    name=f"PaldeaApprovedGeometry{mid}"
    t=deepcopy(tiles[1])
    slot=len(tiles)
    t.attrs.update({"@id":slot,"@name":name.encode(),"@tileset_name":name.encode(),
       "@autotile_names":[b""]*7,"@panorama_name":b"","@fog_name":b"","@battleback_name":b"",
       "@passages":table([15]*385+[0]),"@priorities":table([0]*386),"@terrain_tags":table([0]*386)})
    tiles.append(t)
    infos[mid]=RubyObject("RPG::MapInfo",{"@name":(title+" [QA]").encode(),
       "@order":max(x.attrs["@order"] for x in infos.values())+1,"@parent_id":0,
       "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    layers=[[385 if (x,y) in floor else 384 for y in range(h) for x in range(w)],[0]*(w*h),[0]*(w*h)]
    native=loads(pack({"width":w,"height":h},slot,layers))
    for ident,(role,loc,transfer) in enumerate(actors,1):
        native.attrs["@events"][ident]=event(crew,role,ident,loc,transfer)
        bindings.append((role,crew,mid,ident,loc))
        require(0<=loc[0]<w and 0<=loc[1]<h and loc not in floor,"Actor stood on an open or invalid cell")
    raw=serialize(native,EVENT_CLASSES)
    check,shape,cells=read_cells(raw)
    require(check==native and shape==(w,h) and cells==sum(layers,[]) and not check.attrs["@encounter_list"],
            "An unrelated transfer, tile, or encounter changed")
    for ident,(role,loc,transfer) in enumerate(actors,1):
        if transfer:
            ops=check.attrs["@events"][ident].attrs["@pages"][0].attrs["@list"]
            require([r.attrs["@code"] for r in ops]==[111,201,0,412,0] and
                    ops[0].attrs["@parameters"]==[12,f"PaldeaStarfall.on_camp_transfer?(@event_id, get_character(0), :{role}, :{crew})".encode()] and
                    ops[1].attrs["@indent"]==1 and ops[1].attrs["@parameters"]==[0,transfer[0],*transfer[1],transfer[2],0],
                    "Unconditional or incorrect transfer")
    (out/"Data"/f"Map{mid}.rxdata").write_bytes(raw)
    Image.new("RGBA",(256,32)).save(out/"Graphics/Tilesets"/f"{name}.png")
    boxes=pages(im,out/"Graphics/Pictures"/f"PaldeaApproved{mid}")
    rasters.append(f"{mid}=>{json.dumps([w,h,boxes])}")
    return hash_of(raw)

def stage(stock,archive,donor,out):
    stock,archive=(p.resolve(strict=True) for p in (stock,archive))
    require(not out.exists(),"Need new output")
    registry=json.loads((ROOT/"qa/mapid_lab/extended_registry.json").read_bytes())["maps"]
    index=json.loads(child(archive,"index.json").read_bytes())["maps"]
    require(hash_of(donor.read_bytes())==VIOLET_SHA,"Wrong verified character source")
    with zipfile.ZipFile(donor) as z: sprite=z.read(f"Graphics/Characters/{SPRITE}.png")
    require(hash_of(sprite)==SPRITE_SHA,"Signed generic Team Star actor changed")
    for d in ("Data","Graphics/Tilesets","Graphics/Pictures","Graphics/Characters"):
        (out/d).mkdir(parents=True,exist_ok=True)
    (out/"Graphics/Characters"/f"{SPRITE}.png").write_bytes(sprite)
    infos=loads(child(stock,"Data/MapInfos.rxdata").read_bytes())
    tiles=loads(child(stock,"Data/Tilesets.rxdata").read_bytes())
    i0,t0=deepcopy(infos),deepcopy(tiles)
    rows,bindings,rasters=[],[],[]
    for crew,l in LAYOUTS.items():
        mid,region=l["mid"],l["region"]
        _,province,title,artpath,spec=next(x for x in EAST+WEST if x[0]==region)
        signed,meta=crop(archive,index,artpath)
        require(meta["sha256"]==l["sha"] and tuple(meta["tiles"])==l["grid"],"Signed provincial art changed")
        for n,owner in ((region,province),(mid,l["owner"])):
            key="paldea:sv:"+owner
            require([k for k,v in registry.items() if v["id"]==n]==[key] and n not in infos and
                    registry[key]["owner"]=="paldea","MapID collision or ownership drift")
        bitmap=signed.convert("RGB")
        region_floor=l["frontage"]
        camp_floor=l["floor"]
        reviewed_floor=reviewed(signed,spec)
        # Pending route links remain sealed: local opening does not pretend to
        # solve the existing road gaps at the painted compound/riverbanks.
        merged=reviewed_floor|region_floor
        require(connected(merged,l["door_face"])==region_floor and reviewed_floor.isdisjoint(region_floor),
                "Isolated local camp changed the older signed corridor")
        require(connected(camp_floor,l["door_face"])==camp_floor and
           all(dry(bitmap,p) for p in region_floor|camp_floor|{l["guard"],l["boss"]}),
           f"Signed {crew} camp contains unsigned ground")
        for role in ("guard","door","bell","boss"):
            face=l[role+"_face"]
            require(adjacent(l[role],face) and face in (region_floor if role in ("guard","door") else camp_floor),
                    "Actor not reachable from its signed local landing")
        for door in (l["door"],l["bell"]):
            x,y=door
            require(sum(p==FACADE for p in bitmap.crop((32*x,32*y,32*(x+1),32*(y+1))).getdata())>=170,
                    "The exact bell or threshold is not on its approved drawn facade")
        ox,oy,w,h=l["crop"]
        def local(xy): return xy[0]-ox,xy[1]-oy
        face=l["door_face"]
        ra=make_map(crew,region,title,signed,merged,
             [("guard",l["guard"],None),("camp_door",l["door"],(mid,local(face),8))],
             infos,tiles,out,bindings,rasters)
        ca=make_map(crew,mid,f"Acampamento {crew.title()}",
             signed.crop((32*ox,32*oy,32*(ox+w),32*(oy+h))),{local(p) for p in camp_floor},
             [("camp_exit",local(l["door"]),(region,face,2)),("bell",local(l["bell"]),None),
              ("boss",local(l["boss"]),None)],infos,tiles,out,bindings,rasters)
        rows.append(dict(crew=crew,region=region,mid=mid,original_cells=len(reviewed_floor),
             signed_local_cells=len(region_floor),crop_floor_cells=len(camp_floor),crop=l["crop"],
             source_sha256=l["sha"],region_map_sha256=ra,camp_map_sha256=ca,global_ingress=False))
    ni,nt=serialize(infos),serialize(tiles)
    require(loads(ni)==infos and loads(nt)==tiles and len(tiles)==len(t0)+6 and
            tiles[:len(t0)]==t0 and len(infos)==len(i0)+6 and all(infos[k]==v for k,v in i0.items()),
            "Unrelated map data changed")
    (out/"Data/MapInfos.rxdata").write_bytes(ni)
    (out/"Data/Tilesets.rxdata").write_bytes(nt)
    (out/"3-camps-raster-fragment.rb").write_text(",\n".join(rasters)+"\n",encoding="utf8")
    ruby_rows=[f"[:{role},:{crew},{mid},{ident},{json.dumps(list(loc))},{json.dumps(label(role,crew))}]"
               for role,crew,mid,ident,loc in bindings]
    (out/"3-camps-binding.rb").write_text("PaldeaStarfall.bind!([\n"+",\n".join(ruby_rows)+
                                         "\n], append:true)\n",encoding="utf8")
    files={p.relative_to(out).as_posix():hash_of(p.read_bytes()) for p in out.rglob("*") if p.is_file()}
    (out/"3-camps-source.json").write_text(json.dumps(dict(qa_only=True,engine_tested=False,rows=rows,
        bindings=bindings,boss_sprite_placeholder=True,ownerwise_merge_required=True,files=files),indent=2)+"\n",
        encoding="utf8")
    print("PALDEA_STARFALL_THREE_LOCAL_CAMPS_STATIC_OK",len(rows),len(bindings))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("stock","archive","donor","out"): p.add_argument(name,type=Path)
    a=p.parse_args()
    stage(a.stock,a.archive,a.donor,a.out)
