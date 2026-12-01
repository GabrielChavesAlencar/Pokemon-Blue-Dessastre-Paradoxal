"""Guard the actual donor R36/R37 seam on both maps, with one paired lane."""
from copy import deepcopy
import re
import subprocess
import sys

from qa.unified_campaign import johto_r36_sudowoodo_native as prior
from server.ruby_marshal import loads, text

pre=prior.pre
gold=pre.gold
a=pre.a
REQUIRE=a.REQUIRE
R36,R37,ECR=(116,117,84)
SPEC=(pre.SPEC[0],(R37,"JOHTO_ROUTE_37","Route 37 Regional QA",(76,23),
      "af39243123aaf52b11ecc136b04ca3fce4123c0a5410aac04cb716bbda75169e",
      "b5c330356b90d35183855f4df10e792c06954782c0facf6bf2ccc5006f436652"))
SOURCE_ROW=pre.east.SOURCE_EXCLUDED[1]
ECR_EXCLUDED=dict(from_id=ECR,from_edge="South",from_offset=10,to_id=R37,to_edge="North",to_offset=0)
XS=(26,27,28,29)
PRIMARY=3
TILE=1019
HOME=pre.HOME
WAY=(28,12)
LEGS=[40,1,1,1,12,12,1,38]
STEPS=sum(LEGS)+2
SCRIPT="BlueJohtoEcruteak.route36"
ECR_REL="scripts/regions/JohtoEcruteak.rb"
ECR_BLOB="8c30b2184529deebe449ef09c6943c57249f748a"
ECR_LOAD="Data/blue-johto-r36-r37-ecruteak.rb"
V23_BLOB="cd838581b2b67104f8d482549f039811f5aea073"
HARNESS="Data/blue-johto-r36-r37-native.rb"
RUBY="qa/unified_campaign/JohtoR36R37NativeCheck.rb"
MODULE="JohtoR36R37NativeCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_GATED_R36_R37_NATIVE_ROUNDTRIP_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=24
PRIOR={"native_sudowoodo_ko_and_south_lane":{"run":46718089051,"job":142895636180,
         "commit":"1a4364053cebe7594674427dbb3994e844658f54",
         "harness_git_blob":V23_BLOB,"marker":prior.STATUS},
       "ilex_passed":{"run":46653668757,"commit":"8c1bf10f74d457acd8010a2a93ea744c2260bba8"}}
PHASES=("R36_R37_NATIVE_NEGATIVE_BORDER_APPROACH","R36_R37_NATIVE_ONE_SHOT_GUARD",
        "R36_R37_NATIVE_GUARD_OPENS_ONE_MIRRORED_PAIR","R36_R37_NATIVE_PBS_OUTBOUND",
        "R36_R37_NATIVE_WAYPOINT","R36_R37_NATIVE_PBS_RETURN")
ORIGIN=pre.east.ORIGIN
SCOPE={"source_topology_references":{
        ORIGIN+"src/data/map_headers.h":pre.east.south.r35.ORIGINS["src/data/map_headers.h"],
        ORIGIN+"files/fielddata/eventdata/zone_event/037_R36.json":"3671dfed9cbf8dba4e1bc28b6dc60665d7b109c3",
        ORIGIN+"files/fielddata/eventdata/zone_event/038_R37.json":"d61b083903481e99c69ee982cd85eb954f60a78c"},
       "route34_started_on_previously_verified_apron":False,
       "physical_guard_is_regional_qa_proposal_not_original_event":True,
       "seeded_sudowoodo_cleared_from_prior_native_receipt_only_after_refusal":True,
       "no_new_sudowoodo_battle_or_capture":True,"no_ecruteak_loading_or_approval":True,
       "route37_trainers_or_wild_encounters_tested":False,
       "qa_native_self_switches_on_single_pair_not_global_switches":True,
       "excluded_r35_and_ecruteak_donor_connections":[pre.east.SOURCE_EXCLUDED[0],ECR_EXCLUDED]}


def audit(grids,rows):
    g=a.g
    r,s=grids[R36],grids[R37]
    observed36=[x for x in rows if R36 in (x["from_id"],x["to_id"])]
    observed37=[x for x in rows if R37 in (x["from_id"],x["to_id"])]
    REQUIRE(len(observed36)==len(observed37)==2 and all(x in observed36 for x in pre.east.SOURCE_EXCLUDED) and
            SOURCE_ROW in observed37 and ECR_EXCLUDED in observed37,"Conexões originais das rotas não correspondem.")
    pairs=[(f,t) for f,t in g.edge_pairs(grids,SOURCE_ROW) if g.allows(s,f,1) and g.allows(r,t,8)]
    REQUIRE(pairs==[((x,22),(x,0)) for x in XS] and (r.shape,s.shape)==(SPEC[0][3],SPEC[1][3]),
            "Quatro soleiras físicas originais não correspondem.")
    can=g.walk(r,HOME,pre.east.HOLD)
    REQUIRE([can.get((x,0)) for x in XS]==[41,40,39,40],
            "Risco auditado de atalho original mudou; não autorizar costura.")
    barred=tuple((x,0) for x in XS)+pre.east.HOLD
    REQUIRE([g.walk(r,HOME,barred).get((x,1)) for x in XS]==[40,39,38,None] and
            g.walk(r,(28,1),barred).get(HOME)==38 and (29,1) not in g.walk(r,HOME) and g.tile_stack(r,(29,1))==(385,396) and
            [g.walk(s,(28,22),((26,22),(27,22),(29,22))).get(WAY),
             g.walk(s,WAY,((26,22),(27,22),(29,22))).get((28,22))]==[12,12],
            "Abordagem original ou caminho seco da R37 mudou.")
    return list(XS)


def remote_script(other):
    return (f'$game_self_switches[[{other},{PRIMARY},"A"]]=true; '
            f'$map_factory.maps.find {{ |m| m.map_id=={other} }}&.refresh').encode("ascii")


def mount(game,stage,rows,serialize):
    payload,before,ids,widths=gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)
    r36,r37=ids
    helpers=a.opening.gate.tools(a.ci.ROOT)
    classes,page,_,ruby,marshal,_=helpers
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import table_values
    finally:
        sys.path.pop(0)
    tiles=loads(payload[a.o.TILES])
    def op(code,depth,*params):
        return ruby("RPG::EventCommand",code=code,indent=depth,parameters=list(params))
    def block():
        p=page(script="nil")
        p.attrs["@graphic"].attrs["@tile_id"]=TILE
        p.attrs["@list"]=[op(0,0)]
        return p
    for id,y in ((r36,0),(r37,22)):
        rel=f"Data/Map{id:03d}.rxdata"
        model=loads(payload[rel]); original=deepcopy(model.attrs)
        events=model.attrs["@events"]
        native=tiles[model.attrs["@tileset_id"]].attrs
        REQUIRE(tuple(table_values(native[k].data,dimension=1)[1][TILE]
                       for k in ("@passages","@priorities","@terrain_tags"))==(15,0,0),
                "Tile da grade não faz a colisão nativa.")
        for i,x in enumerate(XS,1):
            p=block()
            pages=[p]
            if i==PRIMARY:
                done=page(script="nil")
                done.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"A"})
                done.attrs.update({"@list":[op(0,0)],"@through":True})
                pages.append(done)
                if id==r36:
                    p.attrs["@list"]=[op(111,0,12,SCRIPT.encode()),op(123,1,b"A",0),op(355,1,remote_script(r37)),
                                      op(0,1),op(412,0),op(0,0)]
            events[i]=ruby("RPG::Event",id=i,name=f"JH_R36_R37_QA_BORDER_{i}".encode(),x=x,y=y,pages=pages)
        if id==r36:
            for i,(x,z) in enumerate(pre.east.HOLD,5):
                events[i]=ruby("RPG::Event",id=i,name=f"JH_R36_QA_OLD_HOLD_{i}".encode(),x=x,y=z,pages=[block()])
        REQUIRE(all(v==model.attrs[k] for k,v in original.items() if k!="@events"),"Corredor alterou mapa doador.")
        payload[rel]=marshal(model,classes)
        REQUIRE(loads(payload[rel])==model,"Eventos de fronteira não serializaram.")
    return payload,before,ids,widths


def additional_files(game):
    files=pre.additional_files(game)
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{ECR_REL}")==ECR_BLOB and
            a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prior.RUBY}")==V23_BLOB,"Roteiro/prova de entrada mudou.")
    raw=subprocess.run(["git","cat-file","blob",ECR_BLOB],cwd=a.ci.ROOT,
                       capture_output=True,check=True,timeout=10).stdout
    REQUIRE(0<len(raw)<24000 and b"def self.route36" in raw and b'flags["route36_sudowoodo_cleared"]' in raw,
            "Roteiro original da R36 ausente.")
    return {**files,ECR_LOAD:raw}


def regional_pbs(ids):
    r,s=ids
    return {a.LOCAL_PBS_CONNECTIONS:f"{s},South,0,{r},North,0\n".encode(),
            a.LOCAL_PBS_METADATA:"".join(f"[{id:03d}]\nName = {spec[2]}\nOutdoor = true\n"
            for id,spec in zip(ids,SPEC,strict=True)).encode()}


def preserve_tables(old,new,om,nm,ids):
    r,s=ids
    REQUIRE(isinstance(old,list) and isinstance(new,list) and len(new)==len(old)+1 and new[:-1]==old and
            all(isinstance(k,list) and len(k)==6 and not ({k[0],k[3]}&set(ids)) for k in old),
            "Costura anterior mudou ou vazou outra rota.")
    k=new[-1]
    REQUIRE(len(k)==6 and [k[0],text(k[1]),k[2],k[3],text(k[4]),k[5]]==[s,"S",0,r,"N",0],
            "Ligação nova não é a original pinada.")
    REQUIRE(isinstance(om,dict) and isinstance(nm,dict) and set(nm)-set(om)==set(ids) and
            all(nm.get(n)==m for n,m in om.items()) and all(nm[n].attrs["@outdoor_map"] is True and
            text(nm[n].attrs["@real_name"])==spec[2] for n,spec in zip(ids,SPEC,strict=True)),
            "Metadata regional não foi preservada.")


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return ("JOHTO_R36_R37_NATIVE_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode()


def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo das rotas inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==11 and ls[:2]==["JOHTO_R36_R37_NATIVE_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),
            "Wire das rotas inválido.")
    r,s=ids
    expected=[[r,*HOME],LEGS,[0]*8,[0,0,0,1,1,1],[0,0,1,0,0,0,1,0],
              [r,28,0,8,s,28,22],[s,*WAY],[s,28,22,2,r,28,0],[r,*HOME,STEPS,STEPS,0]]
    REQUIRE([list(map(int,line.split(","))) for line in ls[2:]]==expected,
            "Não comprovou borda bloqueada, liberação pareada ou retorno reais.")
    return {"native_map_factory_border_crossings":2,"stock_pbs_lane_pairs":list(XS),
            "outbound_and_inbound_blocked_lane_count_before_clear":4,
            "source_route36_guard_denied_then_allowed":True,
            "stock_pbs_only_tested_open_pair_x":28,"native_walk_steps":STEPS,
            "native_r37_waypoint_reached":list(WAY),"native_qa_r36_roundtrip":True,
            "additional_battles":0,"synthetic_autosaves":0}


if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional R36/R37 não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
