"""Stage only the approved Verdant gallery and the optional pre-trial QA round trip."""
from copy import deepcopy
from hashlib import sha1,sha256
import json
from struct import pack
from alola_primary_v01_opening import add_new,dry,layout,need,obj
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads,RubyData
from stage import serialize

KEY="alola:usum:verdant_cavern"
MAP=6032
ART="cbb24aa2d5c5db35deb4d1914a61d877607aae21"
ATLAS="0e62c5731b40a9be632cf43a8d5bd28618008d9a4787204380a2fc6c27924e90"
MASKS={
 "passages":"e8f58e51740374837ca11e286c2c4fb80a89c4a06ae523dce782883cf866c135",
 "priorities":"c229c717784b06fd39f87d2fa2e7c50792bb7249fc4df1003aba1e51342b6a43",
 "terrain_tags":"6970fde21dc7262b39002abf74c3911032c6422aaafff54fb0b6f7505be0a6a2",
}
R_EDGE,R_STAND=(37,9),(37,8)
V_EDGE,V_STAND=(15,28),(15,27)
NORTH=(34,3)
DEN,NEAR_CROSSING,TOTEM=(7,9),(17,14),(20,5)

def eligible(entry):
    return all(sha256(entry.attrs["@"+k].data).hexdigest()==v for k,v in MASKS.items())

def palette(source,game):
    stock_path=game/"Data/Tilesets.rxdata"
    stock=stock_path.read_bytes()
    existing=loads(stock)
    donor_table=(source/"Data/Tilesets.rxdata").read_bytes()
    donor=[e for e in loads(donor_table) if e and e.attrs["@tileset_name"]==b"Caves" and eligible(e)]
    png=(source/"Graphics/Tilesets/Caves.png").read_bytes()
    need(len(donor)==1 and sha256(png).hexdigest()==ATLAS,"pinned FRLG Caves palette is not the approved source")
    names=donor[0].attrs["@autotile_names"]
    expected=[(source/"Graphics/Autotiles"/(n.decode("ascii")+".png")).read_bytes() if n else None for n in names]
    for i,e in enumerate(existing):
        if not e or not eligible(e):
            continue
        n=e.attrs["@tileset_name"].decode("ascii")
        t=game/"Graphics/Tilesets"/(n+".png")
        if e.attrs["@id"]!=i or not t.is_file() or t.read_bytes()!=png:
            continue
        actual=e.attrs["@autotile_names"]
        if len(actual)!=len(names):
            continue
        paths=[game/"Graphics/Autotiles"/(label.decode("ascii")+".png") if label else None for label in actual]
        if all(p is None if content is None else p is not None and p.is_file() and p.read_bytes()==content
               for p,content in zip(paths,expected)):
            return e,sha256(stock).hexdigest()
    sheet=deepcopy(donor[0])
    alias="AlolaQA_Verdant_Caves"
    sheet.attrs["@id"]=len(existing)
    sheet.attrs["@tileset_name"]=alias.encode("ascii")
    sheet.attrs["@name"]=b"Alola QA Verdant Caves"
    with (game/"Graphics/Tilesets"/(alias+".png")).open("xb") as f:
        f.write(png)
    labels=[]
    for i,content in enumerate(expected):
        if content is None:
            labels.append(b"")
            continue
        bridge=f"{alias}_Auto{i}"
        with (game/"Graphics/Autotiles"/(bridge+".png")).open("xb") as f:
            f.write(content)
        labels.append(bridge.encode("ascii"))
    sheet.attrs["@autotile_names"]=labels
    out=serialize([*existing,sheet])
    need(loads(out)[:-1]==existing and stock_path.read_bytes()==stock and
         (source/"Data/Tilesets.rxdata").read_bytes()==donor_table,"Verdant palette would change existing records")
    stock_path.write_bytes(out)
    return sheet,sha256(out).hexdigest()

def mount(route_blob,raw,reg,route_sheet,cave_sheet,index,file_names):
    raw=raw.replace(b"\r\n",b"\n")
    need(sha1(f"blob {len(raw)}\0".encode("ascii")+raw).hexdigest()==ART and eligible(cave_sheet),
         "the approved gallery or tileset has changed")
    owners=reg["maps"]
    need([k for k,row in owners.items() if row["id"]==MAP]==[KEY] and
         owners[KEY]["owner"]=="alola" and owners[KEY]["state"]=="reserved" and
         MAP not in index and "map6032.rxdata" not in {p.casefold() for p in file_names},
         "the gallery has no unique free reserved MapID")
    data=json.loads(raw)
    need(data["map_id"]==MAP and len(data["sectors"])==2 and data["runtime_validated"] is False and
         data["functional_transfers"] is False,"Verdant is not the approved two-sector design")
    gallery,totem=data["sectors"]
    need(gallery["size"]==[36,29] and totem["size"]==[22,19] and
         all(s["atlas_sha256"]==ATLAS and s["tile_px"]==32 for s in data["sectors"]),"wrong approved Verdant geometry")
    expected={"Chegada da Rota 2":V_STAND,"Primeiro esconderijo":DEN,"Travessia central":(14,15),"Porta do Totem":TOTEM}
    need({a["name"]:tuple(a["tile"]) for a in gallery["anchors"]}==expected,"approved Verdant anchors differ")
    w,h=gallery["size"]
    layers=gallery["layers"]
    cap=(len(cave_sheet.attrs["@passages"].data)-20)//2
    need(len(layers)==3 and all(len(l)==w*h and all(type(t) is int and (t in (0,48) or 384<=t<cap)
        for t in l) for l in layers),"Verdant contains unaudited tile IDs")
    flat=[t for l in layers for t in l]
    table=RubyData("Table",pack("<5I",3,w,h,3,len(flat))+pack(f"<{len(flat)}H",*flat))
    silent=obj("AudioFile",name=b"",volume=100,pitch=100)
    cave=obj("Map",width=w,height=h,tileset_id=cave_sheet.attrs["@id"],autoplay_bgm=False,bgm=silent,
             autoplay_bgs=False,bgs=silent,encounter_list=[],encounter_step=30,data=table,events={})
    route=loads(route_blob)
    orig=layout(route)
    old=dict(route.attrs["@events"])
    need(orig[:2]==(40,36) and set(old)=={1,20,21,22,23,24},"wrong accepted Route 2 predecessor")
    rf=dry(route,route_sheet)-{R_EDGE,(15,16)}
    cf=dry(cave,cave_sheet)
    need({R_STAND,NORTH}<=rf and {V_STAND,DEN,NEAR_CROSSING,TOTEM}<=cf and (14,15) not in cf,
         "Verdant approach or impassable crossing changed")
    add_new(route,{25:portal(25,"Alola V01: Rota 2 para galeria de Verdant",R_EDGE,MAP,V_STAND,8,
                         "BlueAlolaV01VerdantGallery.can_enter?")})
    add_new(cave,{1:portal(1,"Alola V01: Galeria de Verdant para Rota 2",V_EDGE,6011,R_STAND,8,
                        "BlueAlolaV01VerdantGallery.can_return?")})
    rb,cb=[serialize(x,extra_classes=CLASSES) for x in (route,cave)]
    r2,c2=loads(rb),loads(cb)
    need(r2==route and c2==cave and layout(r2)==orig and layout(c2)==(w,h,[tuple(x) for x in layers])
         and all(r2.attrs["@events"][i]==v for i,v in old.items()) and set(c2.attrs["@events"])=={1},
         "Verdant mount altered earlier map, tiles or chamber availability")
    return rb,cb,{"route-out":path(NORTH,R_STAND,rf),"gallery-den":path(V_STAND,DEN,cf),
        "gallery-crossing":path(DEN,NEAR_CROSSING,cf),"gallery-front":path(NEAR_CROSSING,TOTEM,cf),
        "gallery-back":path(TOTEM,V_STAND,cf)}
