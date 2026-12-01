"""Physical candidate Ilex north gatehouse -> authored Route34 paved apron."""
from copy import deepcopy
from pathlib import Path
import sys
from qa.unified_campaign import johto_native_overlay as o
from qa.unified_campaign import johto_route32_south_audit as g
from qa.unified_campaign import johto_ilex_cut as i
from server.ruby_marshal import RubyData,loads,text

REQUIRE=o.REQUIRE
R34=113
TERRAIN_SHA="b4ab785db2eb65ade4c090be9c3407b20a31ffcf822c7502455e3eb93dae6858"
HGSS={**i.HGSS,"165_R34R0201.json":"fcd95cb7ea65ba0dd994f24d1b2b08937ac58b96",
      "035_R34.json":"03f65d2098d0fcd7a6806cc762d6f4b49fa8edc0"}
F_DOOR,F_ARRIVE=(21,22),(21,23)
G_SOUTH,G_S_ARRIVE=(5,12),(5,11)
G_NORTH,G_N_ARRIVE=(5,2),(5,3)
R_APRON,R_ARRIVE,R_MARK=(34,29),(34,28),(33,28)
# This proposed regional gate witnesses learning the actual HM. Stock MUI
# intentionally treats a compatible species as a field-skill user elsewhere.
LEARNED_CUT='$player.pokemon_party.any? { |pkmn| pkmn.hasMove?(:CUT) }'
COND=('BlueJohtoGoldenrod.progress.fetch("ilex_cut_rewarded", false) == true && '
      f'BlueJohtoAzalea.cut_allowed?({LEARNED_CUT})')
CALL=f"BlueJohtoGoldenrod.forest_exit({LEARNED_CUT})"


def path_plan(ids):
    _,_,f,_,r,gate=ids
    return [(f,5,F_DOOR,gate,G_S_ARRIVE,8),(gate,1,G_NORTH,r,R_ARRIVE,8),
            (r,1,R_APRON,gate,G_N_ARRIVE,2),(gate,2,G_SOUTH,f,F_ARRIVE,2)]


def mount(payload,infos,ids,tools):
    classes,page,_,ruby,marshal,_=tools
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import room_grid,table_values
    finally:
        sys.path.pop(0)
    _,_,f,_,r,gate=ids
    def rel(n): return f"Data/Map{n:03d}.rxdata"
    maps={n:loads(payload[rel(n)]) for n in (f,r)}
    before={n:dict(m.attrs) for n,m in maps.items()}
    REQUIRE(len(set(ids))==6 and gate not in infos and tuple(before[f]["@events"])==(1,2,3,4) and
            before[r]["@events"]=={} and o.sha(before[r]["@data"].data)==TERRAIN_SHA,
            "Mapas candidato de Ilex/Rota34 fora da revisão.")
    tiles=loads(payload[o.TILES])
    def terrain_only(n):
        m=deepcopy(maps[n]);m.attrs["@events"]={}
        return g.Ground(m,tiles)
    forest,route=terrain_only(f),terrain_only(r)
    REQUIRE(route.shape==(64,58) and
            tuple(g.tile_stack(forest,p) for p in (F_DOOR,F_ARRIVE))==((1894,394),(398,)) and
            tuple(g.tile_stack(route,p) for p in (R_APRON,R_ARRIVE,R_MARK,(34,30)))==
            ((96,),(116,),(130,),(1951,96)) and not g.allows(route,(34,30),0),
            "Entrada de Ilex ou pátio pavimentado da Rota34 fora da revisão.")
    b=(i.WOOD,i.FAR0,i.FAR1,i.F_DOOR)
    segments=((i.WOOD_STANCE,i.FAR0_STANCE,24),(i.FAR0_STANCE,i.FAR1_STANCE,21),
              (i.FAR1_STANCE,i.WOOD_STANCE,41),(i.WOOD_STANCE,F_DOOR,190),
              (F_DOOR,F_ARRIVE,1),(F_ARRIVE,F_DOOR,1))
    REQUIRE(all(g.walk(forest,x,b+(() if F_DOOR in (x,y) else (F_DOOR,))).get(y)==n for x,y,n in segments)
            and g.walk(route,R_ARRIVE,(R_APRON,)).get(R_MARK)==1
            and g.walk(route,R_MARK).get(R_APRON)==2,"Corredores de Ilex/Rota34 divergem.")
    inside=26
    REQUIRE(text(tiles[inside].attrs.get("@tileset_name"))=="Inside","Tileset Inside esperado.")
    _,flags=table_values(tiles[inside].attrs["@passages"].data,dimension=1)
    room=loads(payload[rel(ids[3])])
    room.attrs.update({"@width":20,"@height":16,"@events":{},"@encounter_list":[],
                      "@data":RubyData("Table",room_grid("center",flags,20,16))})
    gg=g.Ground(room,tiles)
    REQUIRE(g.walk(gg,G_S_ARRIVE).get(G_NORTH)==9 and g.walk(gg,G_N_ARRIVE).get(G_SOUTH)==9,
            "A proposta de posto norte não tem corredor seco.")
    maps[gate]=room
    row=deepcopy(infos[f]);row.attrs["@parent_id"]=f;row.attrs["@name"]=b"Ilex North Gatehouse Lab";infos[gate]=row
    def event(n,level,*args):
        return ruby("RPG::EventCommand",code=n,indent=level,parameters=list(args))
    for src,e,xy,dst,pt,face in path_plan(ids):
        p=page(warp=(dst,*pt),touch=True)
        args=[0,dst,*pt,face,0]
        p.attrs["@list"][0].attrs["@parameters"][:]=args
        if src==f and e==5:
            p.attrs["@list"]=[event(111,0,12,COND.encode()),event(355,1,CALL.encode()),
                             event(201,1,*args),event(0,1),event(411,0),event(355,1,CALL.encode()),
                             event(0,1),event(412,0),event(0,0)]
        REQUIRE(e not in maps[src].attrs["@events"],"Evento candidato colide com evento existente.")
        maps[src].attrs["@events"][e]=ruby("RPG::Event",id=e,name=f"JH_R34_QA_{e}".encode(),
                                          x=xy[0],y=xy[1],pages=[p])
    out={rel(k):marshal(m,classes) for k,m in maps.items()}
    REQUIRE(all(loads(out[rel(k)])==m for k,m in maps.items()) and
            all(maps[k].attrs[key]==value for k in before for key,value in before[k].items() if key!="@events"),
            "Proposta modificou terreno original em vez dos eventos.")
    return out
