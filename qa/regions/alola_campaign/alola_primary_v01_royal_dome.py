"""Bind the approved Battle Royal lobby and arena to the one owned MapID."""
from hashlib import sha256
import json
from alola_primary_v01_opening import add_new, command, connected, dry, ev, layout, masks, need
from alola_primary_v01_meadow_path import compile_map
from alola_primary_v01_route2_seam import portal
from alola_route01_primary_home import CLASSES
from alola_route01_primary_starter import path
from server.ruby_marshal import loads
from stage import serialize

ROYAL,DOME=6004,6056
MODULE="BlueAlolaV01RoyalDome"
SHA="d199a26a75ef838c5e6a74e056e7acd48cc665d834c19c94237ec52710862bf0"
ATLAS="4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"
FACADE,FACING=(28,13),(28,14)
DOOR_IN,LOBBY=(14,16),(14,15)
MASKED,MASKED_FROM=(14,10),(14,11)
ARENA_IN,ARENA_APPROACH=(14,6),(14,7)
ARENA_OUT,BATTLE_LANDING=(14,41),(14,40)
BATTLE,BATTLE_FROM=(14,34),(14,35)
SIZE=(28,42)
PLACEMENTS=((0,0),(2,21))


def owned_art(raw,reg):
    buff=raw.replace(b"\r\n",b"\n")
    need(sha256(buff).hexdigest()==SHA,"approved Battle Royal Dome art changed")
    record=json.loads(buff)
    rows=reg["maps"]
    key="alola:usum:battle_royal_dome"
    need([k for k,v in rows.items() if v["id"]==DOME]==[key] and rows[key]["owner"]=="alola" and
         rows[key]["state"]=="reserved","Dome MapID not owned by Alola")
    spec=record["sectors"]
    need(record["map_id"]==DOME and record["number"]==8 and not record["functional_transfers"] and
         [a["size"] for a in spec]==[[28,17],[25,21]] and all(a["atlas_sha256"]==ATLAS for a in spec),
         "Dome lobby or arena differs from approved USUM floor plans")
    return spec


def composite(sectors,sheet):
    need(masks(sheet,"@passages",425)&15==15,"Dome separator no longer blocks all movement")
    w,h=SIZE
    layers=[[425]*(w*h),[0]*(w*h),[0]*(w*h)]
    for (dx,dy),mini in zip(PLACEMENTS,sectors):
        mw,mh=mini["size"]
        for z in range(3):
            layer=mini["layers"][z]
            for y in range(mh):
                i=(dy+y)*w+dx
                layers[z][i:i+mw]=layer[y*mw:(y+1)*mw]
    m=compile_map({"size":list(SIZE),"layers":layers},sheet)
    p=layout(m)[2]
    for (dx,dy),mini in zip(PLACEMENTS,sectors):
        mw,mh=mini["size"]
        need(all([k for y in range(mh) for k in p[z][(dy+y)*w+dx:(dy+y)*w+dx+mw]]==mini["layers"][z]
                 for z in range(3)),"Dome composite changed approved pixels")
    return m


def mount(royal_blob,raw,reg,outside,inside,index,files):
    need(DOME not in index and f"map{DOME}.rxdata" not in {p.casefold() for p in files},
         "Battle Royal Dome occupied")
    a=loads(royal_blob)
    old=dict(a.attrs["@events"])
    g=layout(a)
    fx,fy=FACADE
    need(g[:2]==(68,43) and g[2][1][fy*68+fx]==1906 and set(old)=={1,2} and
         [old[2].attrs["@name"],old[2].attrs["@x"],old[2].attrs["@y"]]==
             [b"Alola V01: Fachada do Domo de Batalha",28,16],
         "Royal Avenue no longer has the approved facade or correct phase")
    a.attrs["@events"].pop(2)
    d=composite(owned_art(raw,reg),inside)
    before=layout(d)
    add_new(a,{2:portal(2,"Alola V01: Royal Avenue para Domo",FACADE,DOME,LOBBY,8,f"{MODULE}.into_dome?")})
    add_new(d,{
      1:portal(1,"Alola V01: Domo para Royal Avenue",DOOR_IN,ROYAL,FACING,2,f"{MODULE}.out_dome?"),
      2:ev(2,"Alola V01: Apresentação do Mascarado",MASKED,
           [command(355,f"{MODULE}.introduction".encode()),command(0)],"AlolaV01KukuiKanto"),
      3:portal(3,"Alola V01: Entrada na arena Royal",ARENA_IN,DOME,BATTLE_LANDING,8,f"{MODULE}.into_arena?"),
      4:portal(4,"Alola V01: Arena Royal para saguão",ARENA_OUT,DOME,ARENA_APPROACH,2,f"{MODULE}.out_arena?"),
      5:ev(5,"Alola V01: Demonstração Royal",BATTLE,
           [command(355,f"{MODULE}.demonstration".encode()),command(0)],"AlolaV01KukuiKanto"),
    })
    field=dry(d,inside)-{MASKED,ARENA_IN,BATTLE}
    lobby=connected(LOBBY,field)
    arena=connected(BATTLE_LANDING,field)
    need(not lobby.intersection(arena) and MASKED_FROM in lobby and ARENA_APPROACH in lobby and
         BATTLE_FROM in arena,"Battle Royal interior sectors do not have safe approaches")
    legs={
      "plaza":path((28,17),FACING,dry(a,outside)-{FACADE}),
      "lobby-direct-arena":path(LOBBY,ARENA_APPROACH,field),
      "arena-guide":path(ARENA_APPROACH,MASKED_FROM,field),
      "lobby-guide":path(LOBBY,MASKED_FROM,field),
      "guide-arena":path(MASKED_FROM,ARENA_APPROACH,field),
      "arena-return":path(ARENA_APPROACH,LOBBY,field),
      "battle":path(BATTLE_LANDING,BATTLE_FROM,field),
      "battle-return":path(BATTLE_FROM,BATTLE_LANDING,field),
    }
    m={ROYAL:a,DOME:d}
    out={k:serialize(v,extra_classes=CLASSES) for k,v in m.items()}
    need(g==layout(a) and before==layout(d) and old[1]==a.attrs["@events"][1] and
         all(loads(blob)==m[k] for k,blob in out.items()),"Dome changed geometry or Route 6 return")
    return out,legs
