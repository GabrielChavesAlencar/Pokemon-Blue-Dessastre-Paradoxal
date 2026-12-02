"""Exact original Mt. Mortar 1F western local portal + first back-arch approach."""
from copy import deepcopy
import re,subprocess,sys
from qa.unified_campaign import johto_r42_mortar_approach as prev
from server.ruby_marshal import loads,text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
ROUTE,CAVE=127,128
SPEC=(prev.SPEC[0],(128,"JOHTO_MT_MORTAR","Mt. Mortar Original Entrance 1F Regional QA",(110,100),
      "9f7be9ca074f61d327fc098863e57058f68fe12d29a3df2063acf650a5dc7b42",
      "fadc0511e418c2866d649a78223f76004e6ba9c96cf55dad3729e892a0460961"))
CONNECTION_COUNT,SOURCE_ROW=0,None
HOME,APRON,OUT_DOOR=(15,26),(29,24),(29,23)
IN_LAND,IN_LIP,ARCH=(26,65),(26,66),(40,52)
SHIFT=(6,21)
ORIGINAL_EXT=((20,46),(45,50),(59,53),(70,46))
ORIGINAL_BACK=((34,31),(56,31),(81,31))
LEGS=[16,1,27,28,16]
STEPS=sum(LEGS)
RUBY="qa/unified_campaign/JohtoRoute42MortarWestCheck.rb"
HARNESS="Data/blue-johto-r42-mortar-west.rb"
MODULE="JohtoRoute42MortarWestCheck"
PRIOR_HELPER="qa/unified_campaign/JohtoOlivineLighthouse2FCleanCheck.rb"
HELPER="Data/blue-johto-lighthouse-2f-v57-verified.rb"
SCHEMA=74
STATUS="WINDOWS_REGIONAL_JOHTO_MORTAR_ORIGINAL_WEST_MOUTH_AND_FIRST_BACK_ARCH_PASSED_NOT_RELEASE_APPROVED"
PHASES=("MORTAR_WEST_R42_DRY_APPROACH","MORTAR_WEST_NATIVE_RECIPROCAL_1F_DOOR",
        "MORTAR_WEST_ORIGINAL_FIRST_BACK_ARCH","MORTAR_WEST_NATIVE_PATH_RETURN")
PRIOR={"v73_native_mortar_mouth":{"run":46855540690,"job":143371018750,
       "commit":"52abea30d414a0fb5b1cab4ecb12320194365a42","marker":prev.STATUS,
       "harness_git_blob":"fad07de86e70b352ff64d40f396de61c3b21521e"},
       "v57_native_reciprocal_helper":{"run":46820690259,"job":143258493269,
       "commit":"8d2e5f66ae6792b2a0da695b16496f6de7ee5386",
       "harness_git_blob":"77973da0883d24e510468b57d3f34b0cbefe4181"}}
SCOPE={"route34_started_on_previously_verified_apron":False,"v73_portal_access_reused_without_surf_replay":True,
       "both_donor_terrain_tables_and_assets_bit_for_bit_unchanged":True,
       "only_two_qa_events_not_author_imported_events":True,
       "original_west_pair_raw_hgss_coordinates":[[436,171],[20,46]],
       "exact_indoor_coordinate_translation_from_four_exits_and_three_back_arches":SHIFT,
       "visible_exit_frame_is_solid_and_remains_untouched":True,
       "exit_event_one_tile_inside_native_DryFoot_lip":IN_LIP,
       "entrance_native_landing_no_retrigger":IN_LAND,"only_first_back_arch_approach_no_transfer":ARCH,
       "other_portals_and_floors_sealed_no_mahogany_or_story":True,
       "hgss_geometry_references":prev.SCOPE["cave_source_references"]}

def translate(xy):
    return tuple(x+y for x,y in zip(xy,SHIFT,strict=True))

def audit(grids,rows):
    c,g=grids[CAVE],a.g
    relevant=[r for r in rows if {ROUTE,CAVE}&{r["from_id"],r["to_id"]}]
    REQUIRE(relevant==[dict(from_id=131,from_edge="West",from_offset=48,to_id=127,to_edge="East",to_offset=0),
                       dict(from_id=87,from_edge="West",from_offset=0,to_id=127,to_edge="East",to_offset=0)],
            "O autor apresenta conexão diferente; reauditar a montagem.")
    r=grids[ROUTE]
    exteriors=[translate(p) for p in ORIGINAL_EXT]; arches=[translate(p) for p in ORIGINAL_BACK]
    REQUIRE(exteriors==[(26,67),(51,71),(65,74),(76,67)] and arches==[ARCH,(62,52),(87,52)] and
       all(g.tile_stack(c,xy)==(705,433,384) and g.tile_stack(c,(xy[0],xy[1]-1))[0]==697 and
           not g.allows(c,xy,0) for xy in exteriors) and
       [g.tile_stack(c,xy) for xy in arches]==[(590,392),(590,393),(590,516)] and
       all(g.tile_stack(c,(x-1,y))[0]==589 and g.tile_stack(c,(x+1,y))[0]==591 for x,y in arches),
       "Portais traduzidos da fonte já não alinham.")
    wi=g.walk(c,IN_LAND,(IN_LIP,))
    REQUIRE(len(wi)==127 and not any(xy in wi for xy in (*exteriors,*arches[1:],(51,70),(65,73),(76,66))) and
       wi.get(ARCH)==27 and g.walk(c,ARCH).get(IN_LIP)==28 and
       g.tile_stack(c,IN_LAND)==(384,) and g.tile_stack(c,IN_LIP)==(697,392) and
       g.tile_stack(r,OUT_DOOR)==(838,396) and g.tile_stack(r,APRON)==(116,) and
       [g.walk(r,HOME,(OUT_DOOR,)).get(APRON),g.walk(r,APRON).get(OUT_DOOR),
        g.walk(r,APRON,(OUT_DOOR,)).get(HOME)]==[16,1,16],
       "Aproximação ocidental ou setores isolados mudaram.")
    return []

def door_plan(ids):
    r,c=ids
    return ((r,OUT_DOOR,c,IN_LAND,8),(c,IN_LIP,r,APRON,2))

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
        m.attrs["@events"][1]=ruby("RPG::Event",id=1,name=b"JH_MORTAR_WEST_PORTAL_QA",x=xy[0],y=xy[1],pages=[pg])
        REQUIRE(all(m.attrs[k]==v for k,v in stock.items() if k!="@events"),
                "Evento não pode editar terreno ou outro atributo.")
        payload[rel]=marshal(m,classes)
        REQUIRE(loads(payload[rel])==m,"Mapa não serializou.")
    return payload,before,ids,widths

def additional_files(game):
    for path,pin in ((prev.RUBY,PRIOR["v73_native_mortar_mouth"]["harness_git_blob"]),
                     (PRIOR_HELPER,PRIOR["v57_native_reciprocal_helper"]["harness_git_blob"])):
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{path}")==pin,"Recibo ou auxiliar nativo mudou.")
    ruby=subprocess.run(["git","cat-file","blob",PRIOR["v57_native_reciprocal_helper"]["harness_git_blob"]],
        cwd=a.ci.ROOT,capture_output=True,check=True,timeout=10).stdout
    REQUIRE(len(ruby)<8000 and b"def self.cross" in ruby,"A travessia nativa auditada mudou.")
    return {HELPER:ruby}

def regional_pbs(ids):
    return {a.LOCAL_PBS_METADATA:"".join(f"[{i:03d}]\nName = {spec[2]}\nOutdoor = {o}\n"
                     for i,spec,o in zip(ids,SPEC,("true","false"),strict=True)).encode("ascii")}

def preserve_tables(old,new,om,nm,ids):
    REQUIRE(new==old and not any(set(ids)&{row[0],row[3]} for row in old) and
        set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
        [(text(nm[i].attrs["@real_name"]),nm[i].attrs["@outdoor_map"]) for i in ids]==
        [(SPEC[0][2],True),(SPEC[1][2],False)],"Não alterar conexões/metadados stock.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_MORTAR_WEST_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines(); r,c=ids
    REQUIRE(len(ls)==9 and ls[:2]==["JOHTO_MORTAR_WEST_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    expected=[[r,*HOME],LEGS,[r,*OUT_DOOR,c,*IN_LAND,8],[c,*ARCH,590,392],
              [c,*IN_LIP,r,*APRON,2],[r,*HOME],[STEPS,STEPS,0,0,0]]
    REQUIRE([list(map(int,s.split(","))) for s in ls[2:]]==expected,"Soleiras, passos ou arco 1F divergiram.")
    return {"native_1f_west_mouth_roundtrip":True,"native_first_back_arch_approach_no_warp":ARCH,
            "native_dry_steps":STEPS,"synthetic_saves":0,"no_through_route_or_mahogany":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as ex:
        print("Johto Mt. Mortar oeste não completou: "+str(ex),file=sys.stderr)
        sys.exit(1)
