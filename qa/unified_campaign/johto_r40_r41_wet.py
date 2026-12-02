"""Original Route 40/41 aquatic seam, source-pinned native field use and return."""
import re,subprocess,sys
from qa.unified_campaign import johto_r40_local_surf as prev
from server.ruby_marshal import text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
R40,R41=120,122
SOURCE_ROW=dict(from_id=R40,from_edge="South",from_offset=0,to_id=R41,to_edge="North",to_offset=21)
EXCLUDED=(dict(from_id=86,from_edge="East",from_offset=0,to_id=R41,to_edge="West",to_offset=6),
          prev.shore.SOURCE_ROW,prev.shore.EXCLUDED[2])
SPEC=(prev.SPEC[0],(R41,"JOHTO_ROUTE_41","Route 41 Regional Aquatic QA",(70,98),
       "fd5991c24b5d8a7247e2611a9c83f3fcad1727fc9cfddc57138e34f4ecc63f54",
       "6e59efe45a502c04d0be367f38913e2fc6ac42257f832477f47183fc38c7642f"))
HOME,SHORE,BOARD=prev.HOME,prev.SHORE,prev.WATER
R40_EDGE,R41_EDGE,WAY=(34,77),(55,0),(55,3)
PLAN=((2,7),(4,4),(2,1),(4,4),(2,1),(4,2),(2,1),(4,2),(2,2),(4,2),(2,29),(6,1))
RUBY="qa/unified_campaign/JohtoRoute40R41WetCheck.rb"
HARNESS="Data/blue-johto-r40-r41-wet.rb"
HELPER="Data/blue-johto-r40-surf-v46-verified.rb"
MODULE="JohtoRoute40R41WetCheck"
CONNECTION_COUNT=1
SCHEMA=47
STATUS="WINDOWS_REGIONAL_JOHTO_R40_R41_NATIVE_WATER_SEAM_AND_DRY_RETURN_PASSED_NOT_RELEASE_APPROVED"
PHASES=("R40_R41_NATIVE_DRY_APPROACH","R40_R41_NATIVE_SURF_PERMISSION",
        "R40_R41_NATIVE_OUTBOUND_WATER","R41_R40_NATIVE_RETURN_WATER","R40_R41_NATIVE_DRY_RETURN")
PRIOR={**prev.PRIOR,"previous_native_ocean_control":{"run":46795252147,"job":143167656665,
       "commit":"e696a71f42d16859d9f975082d5fe4afd6b6165a","marker":prev.STATUS,
       "harness_git_blob":"cbcd74d4bfe85c9aad56d7db32c5b808dcd5cc9e"}}
SCOPE={"route34_started_on_previously_verified_apron":False,"exact_original_maps_and_single_author_water_edge":True,
       "r40_56_tile_safe_ocean_corridor_plan":PLAN,"forty_eight_static_water_pairs_no_dry_pair":True,
       "chosen_native_reciprocal_landing_points":[R40_EDGE,R41_EDGE],"r41_water_waypoint_only":WAY,
       "r41_entire_region_or_cianwood_not_tested":True,"excluded_donor_edges":EXCLUDED,
       "prior_stock_hm03_and_regional_fog_receipts_reconstituted":True,"no_route_story_flags_or_warps":True}

def walk_water():
    x,y=BOARD
    out=[BOARD]
    for d,n in PLAN:
        dx,dy={2:(0,1),4:(-1,0),6:(1,0)}[d]
        for _ in range(n):
            x,y=x+dx,y+dy
            out.append((x,y))
    return out

def audit(grids,rows):
    g=a.g; r,s=grids[R40],grids[R41]
    related=[p for p in rows if {R40,R41}&{p["from_id"],p["to_id"]}]
    REQUIRE(related==[EXCLUDED[0],SOURCE_ROW,*EXCLUDED[1:]],"Inventário de costuras fonte mudou.")
    pairs=g.edge_pairs(grids,SOURCE_ROW)
    REQUIRE(pairs==[((x,77),(x+21,0)) for x in range(48)] and (R40_EDGE,R41_EDGE) in pairs and
        all(g.surface(r,p)==g.surface(s,q)==7 and not(g.allows(r,p,1) and g.allows(s,q,8)) for p,q in pairs),
        "Costura do mar, largura ou ausência de caminho seco mudaram.")
    path=walk_water()
    REQUIRE(len(path)==57 and len(set(path))==57 and path[-1]==R40_EDGE and
      all(g.surface(r,p)==7 and g.tile_stack(r,p) in ((212,),(192,)) for p in path) and
      all(g.surface(s,(55,y))==7 and g.tile_stack(s,(55,y))==(192,) for y in range(4)) and
      [g.walk(r,x).get(y) for x,y in ((HOME,SHORE),(SHORE,HOME))]==[3,3],
      "Percurso não é uma faixa de água nativa sem rocha ou uma margem seca.")
    return []

def mount(game,stage,rows,serialize):
    return gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)

def additional_files(game):
    pin=PRIOR["previous_native_ocean_control"]["harness_git_blob"]
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==pin,
            "Prova Surf costeiro fora de revisão.")
    helper=subprocess.run(["git","cat-file","blob",pin],cwd=a.ci.ROOT,capture_output=True,check=True,timeout=10).stdout
    REQUIRE(len(helper)<12200 and b"module JohtoRoute40LocalSurfCheck" in helper,
      "Fonte Surf nativa fixada ausente.")
    return {**prev.additional_files(game),HELPER:helper}

def regional_pbs(ids):
    r,s=ids
    return {a.LOCAL_PBS_CONNECTIONS:f"{r},South,0,{s},North,21\n".encode(),
            a.LOCAL_PBS_METADATA:"".join(f"[{i:03d}]\nName = {spec[2]}\nOutdoor = true\n"
                    for i,spec in zip(ids,SPEC,strict=True)).encode()}

def preserve_tables(old,new,om,nm,ids):
    r,s=ids
    REQUIRE(isinstance(old,list) and isinstance(new,list) and len(new)==len(old)+1 and new[:-1]==old and
      not any({x[0],x[3]}&set(ids) for x in old) and len(new[-1])==6 and
      [new[-1][0],text(new[-1][1]),new[-1][2],new[-1][3],text(new[-1][4]),new[-1][5]]==[r,"S",0,s,"N",21],
      "Só era permitida a costura d'água original com deslocamento 21.")
    REQUIRE(set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
      all(text(nm[i].attrs["@real_name"])==spec[2] and nm[i].attrs["@outdoor_map"] is True for i,spec in zip(ids,SPEC,strict=True)),
      "Metadados originais alterados.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_R40_R41_WET_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==12 and ls[:2]==["JOHTO_R40_R41_WET_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    r,s=ids
    expect=[[r,*HOME],[3,56,3,3,56,3], [1,2,3,0], [1,1,2,1],
        [r,*R40_EDGE,2,s,*R41_EDGE],[s,*WAY,1],[s,*R41_EDGE,8,r,*R40_EDGE],
        [r,s,*R41_EDGE,s,r,*R40_EDGE],[r,*HOME],[6,122,1,128,0,0]]
    REQUIRE([list(map(int,p.split(","))) for p in ls[2:]]==expect,
      "Recibo não comprova as duas transições Surf nativas e retorno seco.")
    return {"two_native_water_crossings":True,"native_map_factory_entry_callbacks":2,
      "native_r41_water_waypoint":WAY,"native_r40_open_water_steps_each_way":56,
      "native_surf_distance":122,"native_steps_including_land":128,"native_surf_sessions":1,
      "native_dry_return":True,"local_route_story_flags_changed":0,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto costura R40/R41 não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
