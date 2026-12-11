"""Mount the approved USUM lab in the disposable Alola primary candidate only."""
from hashlib import sha256
import json
from struct import pack

from alola_primary_v01_opening import add_new, command, dry, ev, layout, need, obj
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import RubyData, loads, text
from stage import serialize

LAB=6031
ROUTE=6010
HOME_STAND=(42,37)
GUIDE=(43,38)
GUIDE_STAND=(42,38)
OUTSIDE_DOOR=(53,54)
OUTSIDE_STAND=(53,55)
LAB_ENTRY=(10,12)
LAB_DOOR=(10,14)
LAB_EXIT_STAND=(10,13)
LAB_ACTOR=(10,5)
LAB_APPROACH=(10,6)
ROUTE_EVENT=6
GUIDE_EVENT=7
GUIDE_ACTION=b"BlueAlolaPrimaryV01Lab.guide"
LAB_HASH="b2fab62b8b18dcc4a02fc71f194d51dfb2995954856de887d53fd707b0c065b8"
DOOR_MARKER="AlolaV01KukuiKanto"  # Transparent: only used by Game_Event to route Action.
ATLAS_HASH="4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
DOOR_CONDITION=b"BlueAlolaPrimaryV01Lab.entering?"
ACTOR_ACTION=b"BlueAlolaPrimaryV01Lab.kukui"

def verified_interior(raw, mid, registry, atlas, sheet):
    # Git for Windows may check out the approved JSON with CRLF.
    raw=raw.replace(b"\r\n",b"\n")
    need(sha256(raw).hexdigest()==LAB_HASH and mid==LAB, "unapproved laboratory matrix")
    owners=registry["maps"]
    key="alola:usum:professor_lab"
    need([k for k,v in owners.items() if v["id"]==mid]==[key] and
         owners[key]["owner"]=="alola" and owners[key]["state"]=="reserved",
         "lab MapID has no exclusive Alola reservation")
    d=json.loads(raw)
    need(d["map_id"]==mid and d["edition_base"]=="Ultra Sun / Ultra Moon" and
         d["revision"]=="v01" and d["functional_transfers"] is False and
         d["runtime_validated"] is False and len(d["sectors"])==1,
         "wrong visual approval or map binding")
    s=d["sectors"][0]
    need(s["size"]==[20,16] and s["atlas"]=="Interior general" and
        s["atlas_sha256"]==ATLAS_HASH and sha256(atlas).hexdigest()==ATLAS_HASH and
        text(sheet.attrs["@tileset_name"]).endswith("Interior general") and s["tile_px"]==32,
        "unverified Kanto interior tileset")
    layers=s["layers"]
    limit=(len(sheet.attrs["@passages"].data)-20)//2
    need(len(layers)==3 and all(len(row)==320 and all(type(x) is int and
         (x==0 or 384<=x<limit) for x in row) for row in layers), "invalid lab tile table")
    expected={"Entrada da Rota 1B":LAB_DOOR,"Chegada no laboratório":LAB_ENTRY,
              "Bancada de Kukui":LAB_ACTOR,"Setor dos equipamentos":(13,7)}
    need({v["name"]:tuple(v["tile"]) for v in s["anchors"]}==expected,
         "lab art anchors drifted")
    return layers

def wire_lab(route_blob, approved, registry, outside_sheet, inside_sheet, inside_atlas):
    layers=verified_interior(approved,LAB,registry,inside_atlas,inside_sheet)
    route=loads(route_blob)
    prior=dict(route.attrs["@events"])
    w,h,raster=layout(route)
    need((w,h)==(68,65) and sorted(prior)==[1,2,3,4,5,101,102] and
         outside_sheet.attrs["@id"]==route.attrs["@tileset_id"] and
         raster[1][OUTSIDE_DOOR[0]+OUTSIDE_DOOR[1]*w]==1993,
         "wrong Route 1 stage or doorway")
    occupied={(a.attrs["@x"],a.attrs["@y"]) for a in prior.values()}
    road=dry(route,outside_sheet)-occupied
    need({OUTSIDE_DOOR,OUTSIDE_STAND,HOME_STAND,GUIDE,GUIDE_STAND}<=road,
         "lab or guide approach is occupied")
    path_cells=road-{OUTSIDE_DOOR,GUIDE}
    home_guide=path(HOME_STAND,GUIDE_STAND,path_cells)
    guide_door=path(GUIDE_STAND,OUTSIDE_STAND,path_cells)
    back=path(OUTSIDE_STAND,HOME_STAND,path_cells)
    iki_home=path((8,4),HOME_STAND,path_cells)
    need(len(home_guide)==1 and 20<=len(guide_door)<=35 and
         25<=len(back)<=35 and 70<=len(iki_home)<=100,"lab walk from the house drifted")
    entry=ev(ROUTE_EVENT,"Alola V01: laboratório de Kukui",OUTSIDE_DOOR,
       [command(111,12,DOOR_CONDITION),command(201,0,LAB,*LAB_ENTRY,8,0,indent=1),
        command(412),command(0)],DOOR_MARKER)
    entry.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
    guide=ev(GUIDE_EVENT,"Alola V01: Lillie nos Arredores",GUIDE,
        [command(355,GUIDE_ACTION),command(0)],"AlolaV01LillieKanto")
    guide.attrs["@pages"][0].attrs["@graphic"].attrs["@direction"]=4
    add_new(route,{ROUTE_EVENT:entry,GUIDE_EVENT:guide})
    all_tiles=[t for row in layers for t in row]
    table=RubyData("Table",pack("<5I",3,20,16,3,len(all_tiles))+pack(f"<{len(all_tiles)}H",*all_tiles))
    audio=obj("AudioFile",name=b"",volume=100,pitch=100)
    lab=obj("Map",width=20,height=16,tileset_id=inside_sheet.attrs["@id"],autoplay_bgm=False,
            bgm=audio,autoplay_bgs=False,bgs=audio,encounter_list=[],encounter_step=30,data=table,events={})
    room=dry(lab,inside_sheet)
    need({LAB_ENTRY,LAB_EXIT_STAND,LAB_DOOR,LAB_ACTOR,LAB_APPROACH}<=room,
         "dry accessible tiles required for Kukui and lab exits")
    talk=path(LAB_ENTRY,LAB_APPROACH,room-{LAB_DOOR,LAB_ACTOR})
    exit_walk=path(LAB_APPROACH,LAB_EXIT_STAND,room-{LAB_DOOR,LAB_ACTOR})
    need((len(talk),len(exit_walk))==(6,7),"Kukui floor or approach changed")
    exit_ev=ev(1,"Alola V01: saída do laboratório",LAB_DOOR,
           [command(201,0,ROUTE,*OUTSIDE_STAND,2,0),command(0)],DOOR_MARKER)
    exit_ev.attrs["@pages"][0].attrs["@graphic"].attrs["@opacity"]=0
    kukui=ev(2,"Alola V01: Kukui e Rotom",LAB_ACTOR,[command(355,ACTOR_ACTION),command(0)],"AlolaV01KukuiKanto")
    kukui.attrs["@pages"][0].attrs["@graphic"].attrs["@direction"]=2
    add_new(lab,{1:exit_ev,2:kukui})
    route_raw,lab_raw=(serialize(x,extra_classes=CLASSES) for x in (route,lab))
    a,b=loads(route_raw),loads(lab_raw)
    need(a==route and b==lab and layout(a)==(w,h,raster) and
         layout(b)==(20,16,[tuple(z) for z in layers]) and all(a.attrs["@events"][k]==v for k,v in prior.items()),
         "lab mount changed approved tile geometry or proved route actors")
    return route_raw,lab_raw,{"iki-to-home":iki_home,"home-to-guide":home_guide,"guide-to-door":guide_door,
                            "back-home":back,"to-kukui":talk,"to-exit":exit_walk}
