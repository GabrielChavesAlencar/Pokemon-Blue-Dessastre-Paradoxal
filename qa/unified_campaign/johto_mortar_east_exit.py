"""Original Eastern Mt. Mortar ↔ R42 and independent dry eastern road boundary."""
from copy import deepcopy
import re,subprocess,sys
from qa.unified_campaign import johto_mortar_back_passage as prev
from server.ruby_marshal import loads,text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
CAVE,ROUTE=128,127
SPEC=(prev.SPEC[0],prev.prev.SPEC[0])
CONNECTION_COUNT,SOURCE_ROW=0,None
HOME,LIP,FRAME=(76,65),(76,66),(76,67)
PORCH,MOUTH,EDGE=(76,25),(76,24),(81,31)
LEGS=[1,11,12]
STEPS=sum(LEGS)
RUBY="qa/unified_campaign/JohtoMortarEastExitCheck.rb"
HARNESS="Data/blue-johto-mortar-east-exit.rb"
MODULE="JohtoMortarEastExitCheck"
SCHEMA=76
STATUS="WINDOWS_REGIONAL_JOHTO_MORTAR_NATIVE_EAST_EXIT_R42_ROAD_AND_RETURN_PASSED_NOT_RELEASE_APPROVED"
PHASES=("MORTAR_NATIVE_EAST_EXIT_OUTWARD","MORTAR_NATIVE_R42_EAST_ROAD_EDGE",
        "MORTAR_NATIVE_R42_EAST_RECIPROCAL_RETURN")
PRIOR={**prev.PRIOR,"v75_native_east_lip":{"run":46858935275,"job":143382740753,
       "commit":"8e4cc547afea904d287449bf2f97cc7689a7e55d","marker":prev.STATUS,
       "harness_git_blob":"5c54ee22a61a99fec7f49dce450e82126faf78fc"}}
SCOPE={"route34_started_on_previously_verified_apron":False,
       "start_one_step_north_of_verified_v75_lip":HOME,
       "exact_hgss_east_pair":[[70,46],[493,171]],
       "reciprocal_external_warp_anchors":[3,5],
       "untouched_author_indoor_and_exterior_geometry":True,
       "eastmost_visible_tile_838_mouth":MOUTH,
       "east_boundary_authored_data_unmounted_native_dry_stance_only":[EDGE,"Mahogany not loaded"],
       "do_not_claim_replayed_west_to_east_corridor":True,
       "hgss_source_refs":prev.SCOPE["hgss_source_refs"]}

def audit(grids,rows):
    c,r=(grids[i] for i in (CAVE,ROUTE)); g=a.g
    relevant=[row for row in rows if {CAVE,ROUTE}&{row["from_id"],row["to_id"]}]
    REQUIRE(relevant==[dict(from_id=131,from_edge="West",from_offset=48,to_id=127,to_edge="East",to_offset=0),
                       dict(from_id=87,from_edge="West",from_offset=0,to_id=127,to_edge="East",to_offset=0)],
            "Costuras autorais mudaram; não tocar nelas nesta prova.")
    mouths=[(x,y) for y in range(r.height) for x in range(r.width) if 838 in g.tile_stack(r,(x,y))]
    east=g.walk(r,PORCH,(MOUTH,)); cave=g.walk(c,HOME,(LIP,))
    REQUIRE(FRAME==prev.prev.translate((70,46)) and
        [g.tile_stack(c,p) for p in (HOME,LIP,FRAME)]==[(384,),(697,392),(705,433,384)] and
        not g.allows(c,FRAME,0) and
        max(mouths)==MOUTH and sorted(mouths)==[(29,23),(52,27),(53,7),(53,18),(76,24)] and
        [g.tile_stack(r,p) for p in (MOUTH,PORCH,EDGE)]==[(838,96),(96,),(384,)] and
        len(east)==82 and len(cave)==126 and (15,26) not in east and (26,66) not in cave and
        [g.walk(c,HOME).get(LIP),east.get(EDGE),g.walk(r,EDGE).get(MOUTH)]==LEGS and
        [y for x,y in sorted(east) if x==81]==list(range(22,33)) and g.allows(r,EDGE,4),
        "Boca leste ou via seca original mudou.")
    return []

def door_plan(ids):
    c,r=ids
    return ((c,LIP,r,PORCH,2),(r,MOUTH,c,HOME,8))

def mount(game,stage,rows,serialize):
    payload,before,ids,widths=gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    for source,xy,dest,arrival,face in door_plan(ids):
        rel=f"Data/Map{source:03d}.rxdata"; m=loads(payload[rel]); stock=deepcopy(m.attrs)
        pg=page(warp=(dest,*arrival),touch=True)
        pg.attrs["@list"][0].attrs["@parameters"][4]=face
        REQUIRE(not m.attrs["@events"] and pg.attrs["@trigger"]==1 and
            [op.attrs["@code"] for op in pg.attrs["@list"]]==[201,0] and
            pg.attrs["@list"][0].attrs["@parameters"]==[0,dest,*arrival,face,0],
            "Somente Player Touch nativo permitido.")
        m.attrs["@events"][1]=ruby("RPG::Event",id=1,name=b"JH_MORTAR_EAST_PORTAL_QA",x=xy[0],y=xy[1],pages=[pg])
        REQUIRE(all(m.attrs[k]==v for k,v in stock.items() if k!="@events"),
                "Evento não pode editar terreno ou outro atributo.")
        payload[rel]=marshal(m,classes)
        REQUIRE(loads(payload[rel])==m,"Mapa não serializou.")
    return payload,before,ids,widths

def additional_files(game):
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==
        PRIOR["v75_native_east_lip"]["harness_git_blob"],"Recibo do lábio leste mudou.")
    return prev.additional_files(game)

def regional_pbs(ids):
    return {a.LOCAL_PBS_METADATA:"".join(f"[{i:03d}]\nName = {spec[2]}\nOutdoor = {o}\n"
                     for i,spec,o in zip(ids,SPEC,("false","true"),strict=True)).encode("ascii")}

def preserve_tables(old,new,om,nm,ids):
    REQUIRE(new==old and not any(set(ids)&{row[0],row[3]} for row in old) and
        set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
        [(text(nm[i].attrs["@real_name"]),nm[i].attrs["@outdoor_map"]) for i in ids]==
        [(SPEC[0][2],False),(SPEC[1][2],True)],"Não alterar conexões/metadados stock.")


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_MORTAR_EAST_EXIT_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1200 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines(); c,r=ids
    REQUIRE(len(ls)==9 and ls[:2]==["JOHTO_MORTAR_EAST_EXIT_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    expected=[[c,*HOME],LEGS,[c,*LIP,r,*PORCH,2],[r,*EDGE,384,0,82,31],
              [r,*MOUTH,c,*HOME,8],[c,*HOME],[STEPS,STEPS,0,0,0]]
    REQUIRE([list(map(int,s.split(","))) for s in ls[2:]]==expected,"Saída, limite da R42 ou volta não corresponde.")
    return {"native_east_door_reciprocal":True,"native_r42_east_road_boundary_only":EDGE,"native_dry_steps":STEPS,
            "no_mahogany_crossing_or_story":True,"synthetic_saves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as ex:
        print("Johto saída leste Mt. Mortar não completou: "+str(ex),file=sys.stderr)
        sys.exit(1)
