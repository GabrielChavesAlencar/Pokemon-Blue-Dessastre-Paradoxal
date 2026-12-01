"""Original shifted R37/Ecruteak seam, guarded native arrival and return."""
from copy import deepcopy
import re
import subprocess
import sys

from qa.unified_campaign import johto_r36_r37_native as prev
from server.ruby_marshal import loads, text

gold=prev.gold
a=prev.a
REQUIRE=a.REQUIRE
ROUTE,CITY=prev.R37,prev.ECR
SPEC=(prev.SPEC[1],(CITY,"JOHTO_ECRUTEAK_CITY","Ecruteak South Regional QA",(82,64),
      "efd4881def48b2b6850500bb0daeda69d27e4c987f49849893a307c2b63cc645",
      "8edfaf56c8ef5564b6060a8b9e6a18feb88ccc4ecf6d31edb2eafa6b64f84bf5"))
SOURCE_ROW=prev.ECR_EXCLUDED
EXCLUDED=(prev.SOURCE_ROW,
          dict(from_id=CITY,from_edge="South",from_offset=0,to_id=94,to_edge="North",to_offset=278),
          dict(from_id=145,from_edge="North",from_offset=222,to_id=CITY,to_edge="South",to_offset=0))
ROUTE_X=prev.XS
CITY_X=tuple(x+10 for x in ROUTE_X)
PRIMARY=2
HOME=prev.WAY
ROUTE_EDGE,CITY_EDGE,ARRIVAL,WAY=(27,0),(37,63),(37,62),(37,61)
LEGS=[13,1,1,1,2,1,1,1,1,1,1,12]
STEPS=sum(LEGS)+2
AUTH="BlueJohtoEcruteak.route37"
STORY="BlueJohtoEcruteak.ecruteak_arrive"
V24_BLOB="0e0f14c56cf10147142e5d5835a9179b12cfca2c"
HARNESS="Data/blue-johto-r37-ecruteak-native.rb"
RUBY="qa/unified_campaign/JohtoR37EcruteakNativeCheck.rb"
MODULE="JohtoR37EcruteakNativeCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_GATED_R37_ECRUTEAK_NATIVE_ARRIVAL_AND_RETURN_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=25
PRIOR={"native_r36_r37":{"run":46721294034,"job":142907134471,
       "commit":"0ef7448c5d897f15bca6342e63b0dfb290c2a407","harness_git_blob":V24_BLOB,"marker":prev.STATUS}}
PHASES=("R37_ECRUTEAK_NATIVE_REJECT_ALL_LANES","R37_ECRUTEAK_NATIVE_ORIGINAL_ROUTE37_GUARD",
        "R37_ECRUTEAK_NATIVE_ORIGINAL_GUARD_UNLOCK",
        "R37_ECRUTEAK_NATIVE_SHIFTED_BORDER","R37_ECRUTEAK_NATIVE_SOUTH_ARRIVAL",
        "R37_ECRUTEAK_NATIVE_REPEAT_NOT_AWARDED","R37_ECRUTEAK_NATIVE_EXACT_SHIFTED_RETURN")
SCOPE={"source_topology_references":{
       prev.ORIGIN+"files/fielddata/eventdata/zone_event/038_R37.json":"d61b083903481e99c69ee982cd85eb954f60a78c",
       prev.ORIGIN+"files/fielddata/eventdata/zone_event/075_T27.json":"8f6fae4c4491b5611057f866564c010d09cd04b2"},
       "route34_started_on_previously_verified_apron":False,
       "regional_qa_proposed_mirrored_gate_not_authored_event":True,
       "previous_r36_opened_reintroduced_only_after_early_refusal":True,
       "narrative_city_arrival_callback_only_no_buildings_trainers_or_other_routes":True,
       "no_burned_tower_dance_theater_gym_or_fog":True,"no_sudowoodo_replay":True,
       "excluded_donor_connection_rows":EXCLUDED}


def audit(grids,rows):
    g=a.g
    r,c=(grids[ROUTE],grids[CITY])
    found=[x for x in rows if {ROUTE,CITY}&{x["from_id"],x["to_id"]}]
    REQUIRE(len(found)==4 and SOURCE_ROW in found and all(x in found for x in EXCLUDED),
            "Costuras originais R37/Ecruteak fora da revisão.")
    pairs=[(p,q) for p,q in g.edge_pairs(grids,SOURCE_ROW) if g.allows(c,p,1) and g.allows(r,q,8)]
    REQUIRE(pairs==[((cx,63),(rx,0)) for rx,cx in zip(ROUTE_X,CITY_X)] and
            (r.shape,c.shape)==(SPEC[0][3],SPEC[1][3]),"Quatro passagens originais com deslocamento 10 mudaram.")
    blocked=tuple((x,0) for x in ROUTE_X)
    points=(HOME,(26,1),(27,1),(28,1),(29,1),(27,1))
    REQUIRE([g.walk(r,p,blocked).get(q) for p,q in zip(points,points[1:])]==LEGS[:5] and
            g.walk(r,(27,1),blocked).get(HOME)==LEGS[-1] and
            [g.walk(c,p).get(q) for p,q in ((CITY_EDGE,ARRIVAL),(ARRIVAL,WAY),(WAY,ARRIVAL),(ARRIVAL,CITY_EDGE))]==[1]*4 and
            [g.tile_stack(c,p) for p in (CITY_EDGE,ARRIVAL,WAY)]==[(112,),(112,),(130,)],
            "Aproximações ou entrada sul da cidade mudaram.")
    return list(ROUTE_X)


def remote_cmd(n):
    return (f'$game_self_switches[[{n},{PRIMARY},"A"]]=true; '
            f'$map_factory.maps.find {{ |m| m.map_id=={n} }}&.refresh').encode()


def mount(game,stage,rows,serialize):
    payload,before,ids,widths=gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)
    route,city=ids
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_violet_stage11 import table_values
    finally:
        sys.path.pop(0)
    tiles=loads(payload[a.o.TILES])
    def op(code,depth,*params):
        return ruby("RPG::EventCommand",code=code,indent=depth,parameters=list(params))
    def add(events,i,xy,pages,label):
        events[i]=ruby("RPG::Event",id=i,name=label.encode(),x=xy[0],y=xy[1],pages=pages)
    for id,y,xs in ((route,0,ROUTE_X),(city,63,CITY_X)):
        rel=f"Data/Map{id:03d}.rxdata"; model=loads(payload[rel]); attrs=deepcopy(model.attrs)
        events=model.attrs["@events"]
        tile=tiles[model.attrs["@tileset_id"]].attrs
        REQUIRE(tuple(table_values(tile[k].data,dimension=1)[1][prev.TILE]
                      for k in ("@passages","@priorities","@terrain_tags"))==(15,0,0),"Grade nativa fora da revisão.")
        for i,x in enumerate(xs,1):
            p=page(script="nil")
            p.attrs["@graphic"].attrs["@tile_id"]=prev.TILE
            p.attrs["@list"]=[op(0,0)]
            ps=[p]
            if i==PRIMARY:
                done=page(script="nil")
                done.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"A"})
                done.attrs.update({"@list":[op(0,0)],"@through":True})
                ps.append(done)
                if id==route:
                    p.attrs["@list"]=[op(111,0,12,AUTH.encode()),op(123,1,b"A",0),op(355,1,remote_cmd(city)),
                                      op(0,1),op(412,0),op(0,0)]
            add(events,i,(x,y),ps,f"JH_R37_CITY_QA_BORDER_{i}")
        if id==city:
            add(events,5,ARRIVAL,[page(script=STORY,touch=True)],"JH_R37_CITY_QA_ARRIVAL")
        REQUIRE(all(v==model.attrs[k] for k,v in attrs.items() if k!="@events"),"Evento alterou terreno doador.")
        payload[rel]=marshal(model,classes)
        REQUIRE(loads(payload[rel])==model,"Eventos QA não serializaram.")
    return payload,before,ids,widths


def additional_files(_game):
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.ECR_REL}")==prev.ECR_BLOB and
            a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==V24_BLOB,"Roteiro ou recibo anterior diverge.")
    raw=subprocess.run(["git","cat-file","blob",prev.ECR_BLOB],cwd=a.ci.ROOT,
                       capture_output=True,check=True,timeout=10).stdout
    REQUIRE(0<len(raw)<24000 and b"def self.route37" in raw and b"def self.ecruteak_arrive" in raw,
            "Roteiro original não está disponível.")
    pinned=a.story.checked_story(a.ci.ROOT,a.ci.run_git)
    del pinned["Data/blue-johto-well-azalea.rb"]
    return {**pinned,prev.ECR_LOAD:raw}


def regional_pbs(ids):
    r,c=ids
    return {a.LOCAL_PBS_CONNECTIONS:f"{c},South,10,{r},North,0\n".encode(),
            a.LOCAL_PBS_METADATA:"".join(f"[{id:03d}]\nName = {spec[2]}\nOutdoor = true\n"
            for id,spec in zip(ids,SPEC,strict=True)).encode()}


def preserve_tables(old,new,om,nm,ids):
    r,c=ids
    REQUIRE(isinstance(old,list) and isinstance(new,list) and len(new)==len(old)+1 and new[:-1]==old and
            all(isinstance(k,list) and len(k)==6 and not ({k[0],k[3]}&set(ids)) for k in old),
            "Costura anterior mudou ou vazou outra rota.")
    k=new[-1]
    REQUIRE(len(k)==6 and [k[0],text(k[1]),k[2],k[3],text(k[4]),k[5]]==[c,"S",10,r,"N",0],
            "Ligação nova não é a original deslocada em dez tiles.")
    REQUIRE(isinstance(om,dict) and isinstance(nm,dict) and set(nm)-set(om)==set(ids) and
            all(nm.get(n)==m for n,m in om.items()) and all(nm[n].attrs["@outdoor_map"] is True and
            text(nm[n].attrs["@real_name"])==spec[2] for n,spec in zip(ids,SPEC,strict=True)),
            "Metadata regional não foi preservada.")


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return ("JOHTO_R37_ECRUTEAK_NATIVE_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode()


def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo do acesso a Ecruteak inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==12 and ls[:2]==["JOHTO_R37_ECRUTEAK_NATIVE_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),
            "Wire da chegada inválido.")
    r,c=ids
    expect=[[r,*HOME],LEGS,[0]*8,[0,0,0,1,1,1],[0,1,0,0,0,1,0,0],
            [r,*ROUTE_EDGE,8,c,*CITY_EDGE],[c,*WAY],[1,1,0,1],
            [c,*CITY_EDGE,2,r,*ROUTE_EDGE],[r,*HOME,STEPS,STEPS,0]]
    REQUIRE([list(map(int,line.split(","))) for line in ls[2:]]==expect,"Não provou visita à cidade e retorno nativos.")
    return {"native_map_factory_border_crossings":2,"native_pbs_offset":10,"all_four_lanes_denied_before_r36_opened":True,
            "only_route37_x27_ecruteak_x37_pair_opened":True,"ecruteak_through_original_arrival_once":True,
            "ecruteak_arrival_touch_events":2,"native_walk_steps":STEPS,"ecruteak_south_road_xy":list(WAY),
            "native_r37_roundtrip":True,"native_battles":0,"synthetic_autosaves":0}


if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional R37/Ecruteak não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
