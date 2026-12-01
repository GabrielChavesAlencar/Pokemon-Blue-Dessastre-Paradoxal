"""Disposable proposal: two donor cave mouths paired by vanilla HGSS orientation."""
import re

from qa.unified_campaign import johto_native_overlay as ov
from qa.unified_campaign import johto_route32_coast as coast
from qa.unified_campaign import johto_route32_south_audit as geo
from server.ruby_marshal import loads

REQUIRE=ov.REQUIRE
SYMBOL="JOHTO_UNION_CAVE"
HARNESS="Data/blue-johto-union-cave-trial.rb"
RECEIPT="blue-johto-union-cave-trial-windows-receipt.json"
HGSS_BLOB="19eb86bda958e1c0a4facfbc8765c3ff09b1218d"
HGSS_URL=("https://github.com/pret/pokeheartgold/blob/1bb969ba758933a0bc319bbf4017ea0a2ffda588/"
          "files/fielddata/eventdata/zone_event/096_D25R0101.json")

EAST_MOUTH, EAST_APRON=(49,16),(49,17)
WEST_MOUTH, WEST_APRON=(12,30),(12,31)
NORTH_OUT, NORTH_APRON=(46,27),(46,26)
SOUTH_OUT, SOUTH_APRON=(46,72),(46,71)
STEPS=[1,112,1,112]
SOURCE_GROUND=("f269283d1cba51d4f2174601792f2377a25879849e2e885c2e7652fbd33dd866",
               "9fa764b9e0c8963f85cdf80db65719319fd6ac6a8780e1084c9ef9a23ad7a33a")
ROWS=("EAST_TO_NORTH","SOUTH_TO_WEST","WEST_TO_SOUTH","NORTH_TO_EAST")


def pbs_preserved(raw, cave):
    rows=[m for line in raw.decode("utf-8-sig").splitlines()
          if (m:=ov.STAGED_EDGE.fullmatch(line.strip()))]
    REQUIRE(not any(cave in (int(m[1]),int(m[4])) for m in rows),
            "O doador agora tem aresta PBS de Union Cave; reauditar antes da proposta.")


def door_plan(route,cave):
    return [(route,1,EAST_MOUTH,cave,NORTH_APRON,8),
            (cave,2,SOUTH_OUT,route,WEST_APRON,2),
            (route,2,WEST_MOUTH,cave,SOUTH_APRON,8),
            (cave,1,NORTH_OUT,route,EAST_APRON,2)]


def checked_geometry(outside, inside):
    REQUIRE(outside.shape==(60,62) and inside.shape==(86,86),
            "Dimensões dos mapas doadores mudaram.")
    signatures=[
        (outside,EAST_MOUTH,(838,394)),(outside,WEST_MOUTH,(838,396)),
        (outside,EAST_APRON,(396,)),(outside,WEST_APRON,(396,)),
        (inside,NORTH_OUT,(697,393)),(inside,SOUTH_OUT,(697,385)),
        (inside,NORTH_APRON,(385,)),(inside,SOUTH_APRON,(393,)),
    ]
    REQUIRE(all(geo.tile_stack(g,p)==want for g,p,want in signatures) and
            all(geo.tile_stack(inside,(x,y))[0]==t
                for y in (NORTH_OUT[1],SOUTH_OUT[1]) for x,t in ((45,696),(47,698))),
            "As duas bocas ou molduras internas não são a revisão auditada.")
    tries=[(outside,EAST_APRON,EAST_MOUTH,WEST_MOUTH),
           (inside,NORTH_APRON,SOUTH_OUT,NORTH_OUT),
           (outside,WEST_APRON,WEST_MOUTH,EAST_MOUTH),
           (inside,SOUTH_APRON,NORTH_OUT,SOUTH_OUT)]
    REQUIRE([geo.walk(g,a,(ignore,)).get(b) for g,a,b,ignore in tries]==STEPS and
            WEST_MOUTH not in geo.walk(outside,EAST_APRON,overestimate_ledge_jumps=True) and
            EAST_MOUTH not in geo.walk(outside,WEST_APRON,overestimate_ledge_jumps=True),
            "O circuito seco ou as parcelas leste/oeste mudaram; reauditar a proposta.")


def mount(payload,scenario,tools):
    classes,page,_,ruby,marshal,_=tools
    route,cave=(scenario["map_ids"][k] for k in (coast.R33,SYMBOL))
    REQUIRE(scenario["runtime_ids_only"] is True and type(route) is int and type(cave) is int
            and route!=cave and all(800<=m<1000 for m in (route,cave)),
            "Union Cave só pode usar cópia efêmera preexistente do runner.")
    pbs_preserved(payload[ov.CONNECTIONS],cave)
    def rel(mid): return f"Data/Map{mid:03d}.rxdata"
    maps={mid:loads(payload[rel(mid)]) for mid in (route,cave)}
    original={mid:dict(world.attrs) for mid,world in maps.items()}
    tiles=loads(payload[ov.TILES])
    REQUIRE(tuple(ov.sha(m.attrs["@data"].data) for m in maps.values())==SOURCE_GROUND,
            "Terreno alvo diverge do pacote auditado.")
    checked_geometry(*(geo.Ground(maps[mid],tiles) for mid in (route,cave)))
    plan=door_plan(route,cave)
    triggers={(src,xy) for src,_,xy,_,_,_ in plan}
    REQUIRE(len(triggers)==len(plan)==4,"Duas portas ocupam a mesma soleira.")
    for name,(src,event,xy,dst,point,face) in zip(ROWS,plan,strict=True):
        old=maps[src].attrs["@events"]
        REQUIRE(event not in old and (dst,point) not in triggers,
                "Transferência encadeada ou evento reaproveitado.")
        p=page(warp=(dst,*point),touch=True)
        op=p.attrs["@list"][0].attrs
        op["@parameters"][4]=face
        REQUIRE([c.attrs["@code"] for c in p.attrs["@list"]]==[201,0] and
                op["@parameters"]==[0,dst,*point,face,0] and p.attrs["@trigger"]==1,
                "Porta não é Player Touch com transferência nativa simples.")
        old[event]=ruby("RPG::Event",id=event,name=("JH_UNION_QA_"+name).encode("ascii"),
                        x=xy[0],y=xy[1],pages=[p])
    out={}
    for mid,w in maps.items():
        REQUIRE(all(w.attrs[k]==v for k,v in original[mid].items() if k!="@events") and
                len(w.attrs["@events"])==2,"Proposta alterou terreno/tile ou misturou eventos.")
        blob=marshal(w,classes)
        REQUIRE(loads(blob)==w,"Marshal alterou a proposta de portas.")
        out[rel(mid)]=blob
    system=loads(payload[ov.SYSTEM])
    spawn=[route,*EAST_APRON]
    expected={**system.attrs,**dict(zip(("@start_map_id","@start_x","@start_y"),spawn))}
    system.attrs.update(expected)
    out[ov.SYSTEM]=marshal(system,ov.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(out[ov.SYSTEM]).attrs==expected,"System de QA perdeu atributos.")
    return out,{"ids":[route,cave],"spawn":spawn,"steps":STEPS,"doors":plan,
                "ground_data_sha256":[ov.sha(original[n]["@data"].data) for n in (route,cave)],
                "before_sha256":[ov.sha(payload[rel(n)]) for n in (route,cave)],
                "after_sha256":[ov.sha(out[rel(n)]) for n in (route,cave)]}


def config(token, trial):
    REQUIRE(re.fullmatch(r"[a-f0-9]{24}",token),"Token inválido para prova da caverna.")
    return ("JOHTO_UNION_PROPOSAL_CONFIG_V1\n"+token+"\n"+",".join(map(str,trial["ids"]))+"\n").encode("ascii")


def proof(raw,token,trial):
    REQUIRE(type(raw) is bytes and len(raw)<600 and raw.endswith(b"\n"),"Recibo da caverna inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==9 and lines[:2]==["JOHTO_UNION_PROPOSAL_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,4})(?:,(?:0|[1-9][0-9]{0,4}))*",s) for s in lines[2:]),
            "Formato do recibo Union Cave inválido.")
    boot,*doors,finish,ticks=[list(map(int,r.split(","))) for r in lines[2:]]
    expected=[[src,e,*xy,dst,*arrival,face,steps] for
              (src,e,xy,dst,arrival,face),steps in zip(trial["doors"],trial["steps"],strict=True)]
    REQUIRE(boot==finish==trial["spawn"] and doors==expected and ticks==[226],
            "Motor não comprovou as quatro soleiras, destinos e caminhada seca de ida e volta.")
    return {"physical_touch_transfers":len(doors),"walk_steps":trial["steps"],"native_steps":ticks[0],
            "northern_exit_to_east_cave_mouth":[49,16],"southern_exit_to_west_cave_mouth":[12,30],
            "returned_to_initial_east_apron":True}
