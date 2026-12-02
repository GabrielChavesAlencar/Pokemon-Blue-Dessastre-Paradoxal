"""Original Cianwood/Route 41 seam and native disembark on the authored dock."""
import re,subprocess,sys
from qa.unified_campaign import johto_r40_r41_wet as prev
from server.ruby_marshal import text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
CITY,R41=86,122
SOURCE_ROW=prev.EXCLUDED[0]
SPEC=((CITY,"JOHTO_CIANWOOD_CITY","Cianwood Original Dock Regional QA",(42,66),
      "bb3d566bb409752255c59a9dcf1d0edc5a1f62cebb2bc59d7528c726ee59a8a0",
      "8fb48077e0d07d79bcb1612f9e2866dc5363ec5f045dde084dfaacff1a2e55b1"),prev.SPEC[1])
HOME,SHORE,BOARD=(33,37),(38,37),(39,37)
CITY_EDGE,R41_EDGE,WAY=(41,37),(0,43),(3,43)
RUBY="qa/unified_campaign/JohtoCianwoodR41DockCheck.rb"
HARNESS="Data/blue-johto-cianwood-r41-dock.rb"
HELPER="Data/blue-johto-r40-r41-v47-verified.rb"
MODULE="JohtoCianwoodR41DockCheck"
CONNECTION_COUNT=1
SCHEMA=48
STATUS="WINDOWS_REGIONAL_JOHTO_R41_CIANWOOD_NATIVE_WATER_SEAM_AND_DOCK_LANDING_PASSED_NOT_RELEASE_APPROVED"
PHASES=("CIANWOOD_NATIVE_DRY_DOCK_APPROACH","CIANWOOD_NATIVE_SURF_PERMISSION",
        "CIANWOOD_R41_NATIVE_OUTBOUND_WATER","R41_CIANWOOD_NATIVE_RETURN_WATER","CIANWOOD_NATIVE_DOCK_LANDING")
PRIOR={**prev.PRIOR,"previous_native_r40_r41_not_replayed":{"run":46797019893,"job":143173541262,
       "commit":"e744d521dd7249570128a85b7bd3dd9cd953896e","marker":prev.STATUS,
       "harness_git_blob":"54006d70ae51c476193e70c903f33dfcf18525d0"}}
SCOPE={"route34_started_on_previously_verified_apron":False,"exact_original_maps_and_single_author_water_edge":True,
       "starts_on_cianwood_authored_dry_dock_not_continuous_from_r40":True,
       "sixty_six_static_water_pairs_no_dry_pair":True,"selected_native_transition_points":[CITY_EDGE,R41_EDGE],
       "r41_local_water_waypoint":WAY,"disembarks_to_original_cianwood_dock":SHORE,
       "excluded_original_edge":prev.SOURCE_ROW,"native_regional_fog_and_hm03_from_verified_prior_receipts":True,
       "no_pharmacy_medicine_request_or_local_story_flags":True,"not_entire_cianwood_or_ocean_campaign":True}

def audit(grids,rows):
    g=a.g; c,s=grids[CITY],grids[R41]
    related=[p for p in rows if {CITY,R41}&{p["from_id"],p["to_id"]}]
    REQUIRE(related==[SOURCE_ROW,prev.SOURCE_ROW],"Inventário de costuras fonte mudou.")
    pairs=g.edge_pairs(grids,SOURCE_ROW)
    REQUIRE(pairs==[((41,y),(0,y+6)) for y in range(66)] and (CITY_EDGE,R41_EDGE) in pairs and
        all(g.surface(c,p)==g.surface(s,q)==7 and not(g.allows(c,p,4) and g.allows(s,q,2)) for p,q in pairs) and
        sum(len(g.tile_stack(c,p))==len(g.tile_stack(s,q))==1 for p,q in pairs)==62,
        "Costura do mar, largura ou ausência de caminho seco mudaram.")
    REQUIRE(all(g.tile_stack(c,(x,37))==(1023,396) for x in range(33,39)) and
      all(g.surface(c,(x,37))==7 and g.tile_stack(c,(x,37))==(192,) for x in range(39,42)) and
      all(g.surface(s,(x,43))==7 and g.tile_stack(s,(x,43))==(192,) for x in range(4)) and
      [g.walk(c,x).get(y) for x,y in ((HOME,SHORE),(SHORE,HOME))]==[5,5] and
      len(g.walk(c,SHORE))==434 and g.allows(c,SHORE,4),
      "Mapa não oferece as células secas do cais e a transição de água original.")
    return []

def mount(game,stage,rows,serialize):
    return gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)

def additional_files(game):
    pin=PRIOR["previous_native_r40_r41_not_replayed"]["harness_git_blob"]
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==pin,
            "Prova Surf costeiro fora de revisão.")
    helper=subprocess.run(["git","cat-file","blob",pin],cwd=a.ci.ROOT,capture_output=True,check=True,timeout=10).stdout
    REQUIRE(len(helper)<12200 and b"module JohtoRoute40R41WetCheck" in helper,
      "Fonte Surf nativa fixada ausente.")
    return {**prev.additional_files(game),HELPER:helper}

def regional_pbs(ids):
    r,s=ids
    return {a.LOCAL_PBS_CONNECTIONS:f"{r},East,0,{s},West,6\n".encode(),
            a.LOCAL_PBS_METADATA:"".join(f"[{i:03d}]\nName = {spec[2]}\nOutdoor = true\n"
                    for i,spec in zip(ids,SPEC,strict=True)).encode()}

def preserve_tables(old,new,om,nm,ids):
    r,s=ids
    REQUIRE(isinstance(old,list) and isinstance(new,list) and len(new)==len(old)+1 and new[:-1]==old and
      not any({x[0],x[3]}&set(ids) for x in old) and len(new[-1])==6 and
      [new[-1][0],text(new[-1][1]),new[-1][2],new[-1][3],text(new[-1][4]),new[-1][5]]==[r,"E",0,s,"W",6],
      "Só era permitida a costura d'água original com deslocamento 6.")
    REQUIRE(set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
      all(text(nm[i].attrs["@real_name"])==spec[2] and nm[i].attrs["@outdoor_map"] is True for i,spec in zip(ids,SPEC,strict=True)),
      "Metadados originais alterados.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_CIANWOOD_R41_DOCK_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==13 and ls[:2]==["JOHTO_CIANWOOD_R41_DOCK_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    r,s=ids
    expect=[[r,*HOME],[5,2,3,3,2,5], [1,2,3,0], [1,1,2,1],
        [r,*CITY_EDGE,6,s,*R41_EDGE],[s,*WAY,1],[s,*R41_EDGE,4,r,*CITY_EDGE],
        [r,s,*R41_EDGE,s,r,*CITY_EDGE],[r,*SHORE,0],[r,*HOME],[10,14,1,24,0,0]]
    REQUIRE([list(map(int,p.split(","))) for p in ls[2:]]==expect,
      "Recibo não comprova as duas transições Surf nativas e retorno seco.")
    return {"two_native_water_crossings":True,"native_map_factory_entry_callbacks":2,
      "native_r41_water_waypoint":WAY,"native_cianwood_dock_landing":SHORE,
      "native_surf_distance":14,"native_steps_including_land":24,"native_surf_sessions":1,
      "start_and_end_on_authored_cianwood_dock":True,"local_route_story_flags_changed":0,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto costura Cianwood/R41 não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
