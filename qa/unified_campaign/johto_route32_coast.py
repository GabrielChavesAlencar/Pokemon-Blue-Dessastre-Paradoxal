"""Read-only original seam check plus a disposable System-only boot scenario."""
from copy import deepcopy
import re

from qa.unified_campaign import johto_native_overlay as ov
from qa.unified_campaign import johto_route32_south_audit as geo
from qa.unified_campaign import johto_route32_gatehouse as gatehouse
from qa.unified_campaign.johto_route32_gate import ROUTE
from server.ruby_marshal import loads, text

WHITEPORT = "JOHTO_WHITEPORT_TOWN"
R33 = "JOHTO_ROUTE_33"
HARNESS = "Data/blue-johto-route32-coast.rb"
RECEIPT = "blue-johto-route32-coast-windows-receipt.json"
REQUIRE = ov.REQUIRE
SOUTH32, NORTH_W, WEST_W, EAST33, MOUTH = (23,74), (23,0), (0,18), (59,18), (49,16)
WALKS = [68,41,12,12,41,68]


def landmarks(ids):
    a,b,c=ids
    return [list(g) for g in ((a,*gatehouse.WAYPOINT),(a,*SOUTH32),(b,*NORTH_W),
                              (b,*WEST_W),(c,*EAST33),(c,*MOUTH))]


def pbs_rows(raw, ids):
    a,b,c=ids
    got=[]
    for line in raw.decode("utf-8-sig").splitlines():
        m=ov.STAGED_EDGE.fullmatch(line.strip())
        if m and {int(m[1]),int(m[4])} in ({a,b},{b,c}):
            got.append(line.strip())
    REQUIRE(len(got)==2 and set(got)=={f"{a},South,0,{b},North,0",f"{c},East,0,{b},West,0"},
            "As costuras do autor R32/Whiteport/R33 não correspondem à origem.")


def compiled_rows(rows, ids):
    a,b,c=ids
    got=[(r[0],text(r[1]),r[2],r[3],text(r[4]),r[5]) for r in rows if {r[0],r[3]} in ({a,b},{b,c})]
    REQUIRE(len(got)==2 and set(got)=={(a,"S",0,b,"N",0),(c,"E",0,b,"W",0)},
            "O motor não compilou exatamente as duas bordas originais.")


def mount(payload, scenario, tools):
    """No asset, map, IDs, events or PBS modifications. Return System only."""
    _,_,_,_,marshal,_=tools
    ids=tuple(scenario["map_ids"][n] for n in (ROUTE,WHITEPORT,R33))
    REQUIRE(scenario["runtime_ids_only"] is True and len(set(ids))==3 and
            all(type(n) is int and 800<=n<1000 for n in ids) and
            scenario["route32"]["gate"]["destination"]==ids[0],
            "O ensaio exige três mapas do overlay Johto efêmero.")
    pbs_rows(payload[ov.CONNECTIONS],ids)
    tiles=loads(payload[ov.TILES])
    worlds=[loads(payload[f"Data/Map{n:03d}.rxdata"]) for n in ids]
    REQUIRE([len(m.attrs["@events"]) for m in worlds]==[1,0,0] and
            text(next(iter(worlds[0].attrs["@events"].values())).attrs["@name"])=="JH_ROUTE32_VIOLET",
            "Algum mapa ganhou eventos; não confundir a boca exterior com entrada.")
    grounds=[]
    for w in worlds:
        clean=deepcopy(w)
        clean.attrs["@events"]={}
        grounds.append(geo.Ground(clean,tiles))
    r,w,t=grounds
    REQUIRE([g.shape for g in grounds]==[(54,75),(54,40),(60,62)] and
            [geo.tile_stack(g,p) for g,p in [(r,gatehouse.WAYPOINT),(r,SOUTH32),(w,NORTH_W),
                                            (w,WEST_W),(t,EAST33),(t,MOUTH)]]==
            [(136,),(98,),(96,),(96,),(96,),(838,394)],
            "As soleiras, caminho ou imagem da boca exterior mudaram.")
    legs=[(r,gatehouse.WAYPOINT,SOUTH32),(w,NORTH_W,WEST_W),(t,EAST33,MOUTH)]
    # Also retain explicit native bidirectional passability evidence at each seam.
    REQUIRE(all(geo.allows(g,p,bit) for g,p,bit in (
        (r,SOUTH32,1),(w,NORTH_W,8),(w,WEST_W,2),(t,EAST33,4))),
        "A costura original cruza um piso bloqueado.")
    steps=[geo.walk(g,a).get(b) for g,a,b in legs]+[geo.walk(g,b).get(a) for g,a,b in reversed(legs)]
    REQUIRE(steps==WALKS,"A caminhada seca de ida e volta não corresponde ao doador.")
    system=loads(payload[ov.SYSTEM])
    marks=landmarks(ids)
    expected={**system.attrs,**dict(zip(("@start_map_id","@start_x","@start_y"),marks[0]))}
    system.attrs.update(expected)
    blob=marshal(system,ov.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(blob).attrs==expected,"System efêmero não preservou os demais atributos.")
    return {ov.SYSTEM:blob},{"ids":ids,"marks":marks,"steps":steps,
                             "unchanged_map_hashes":[ov.sha(payload[f"Data/Map{n:03d}.rxdata"]) for n in ids]}


def config(token, trial):
    REQUIRE(re.fullmatch(r"[a-f0-9]{24}",token),"Token inválido para o ensaio litoral.")
    return ("JOHTO_R32_COAST_CONFIG_V1\n"+token+"\n"+",".join(map(str,trial["ids"]))+"\n").encode("ascii")


def proof(raw,token,trial):
    REQUIRE(type(raw) is bytes and len(raw)<600 and raw.endswith(b"\n"),"Recibo do litoral inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==11 and lines[:2]==["JOHTO_R32_COAST_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,4})(?:,(?:0|[1-9][0-9]{0,4}))*",s) for s in lines[2:]),
            "Wire do litoral inválido.")
    start,first,second,mouth,reverse2,reverse1,finish,walks,tick=[
        list(map(int,r.split(","))) for r in lines[2:]]
    boot,s,n,w,e,door=trial["marks"]
    REQUIRE(start==finish==boot and mouth==door and walks==trial["steps"]==WALKS and tick==[246] and
            [first,second,reverse2,reverse1]==[
                [*s,2,*n],[*w,4,*e],[*e,6,*w],[*n,8,*s]],
            "Game.exe não comprovou todos os percursos e bordas originais em ambos os sentidos.")
    return {"directional_crossing_steps":[[2,4],[6,8]],"walk_steps":walks,"native_steps":tick[0],
            "coast_round_trip_to_initial_checkpoint":True,"r33_east_cave_mouth":[49,16],
            "tested_cave_outside_only":True}
