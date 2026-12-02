"""Local R40 ocean Surf loop at the proven V45 shore. No route story or R41."""
import re,subprocess,sys
from qa.unified_campaign import johto_olivine_r40_shore as shore
from qa.unified_campaign import johto_ecruteak_pond_surf as pond
from server.ruby_marshal import text

a,gold,REQUIRE=shore.a,shore.gold,shore.REQUIRE
SPEC=(shore.SPEC[1],)
SOURCE_ROW=None
CONNECTION_COUNT=0
HOME,SHORE,WATER=shore.RE,shore.SHORE,shore.WATER
WET=(WATER,(47,37),(46,37),(45,37),(45,36),(46,36),WATER)
DIRECTIONS=(2,2,4,4,8,6,6,8)
RUBY="qa/unified_campaign/JohtoRoute40LocalSurfCheck.rb"
HARNESS="Data/blue-johto-r40-local-surf.rb"
MODULE="JohtoRoute40LocalSurfCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_R40_NATIVE_COASTAL_SURF_LOOP_AND_DRY_RETURN_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=46
PHASES=("R40_SURF_ORIGINAL_DRY_APPROACH","R40_SURF_NATIVE_TEACH_HM03","R40_SURF_REGIONAL_NEGATIVE_CONTROLS",
        "R40_SURF_NATIVE_COASTAL_LOOP","R40_SURF_NATIVE_DRY_RETURN")
PRIOR={**pond.PRIOR,"native_pond_hm03_teaching_not_replayed":{"run":46778638276,"commit":"c24b010e2fdcbac9b1f5dc2d3415e8bcd7018543",
       "harness_git_blob":"796e280ee227cd0a666c1ab39a5756807c2a32df","marker":pond.STATUS},
       "native_r40_shore_no_water":{"run":46793336592,"job":143161097314,"commit":"614e9c0b08d8d135556d75f9d61e0543bdac9962",
       "harness_git_blob":"0257778474999baa2aea3778b5307ab703db8478","marker":shore.STATUS}}
SCOPE={"route34_started_on_previously_verified_apron":False,"native_prior_shore_same_map_not_city_replayed":True,
       "original_water_terrain_7_not_pond_6":True,"native_surf_loop_coordinates":[SHORE,*WET,SHORE],
       "regional_fog_and_native_hm03_reconstituted_only_from_prior_receipts":True,
       "no_route_flags_set_no_campaign_callback_route40_route41":True,"no_r41_cianwood_lighthouse_or_menu":True,
       "no_added_events_or_edges_and_unmodified_map":True,"stock_following_pokemon_retained":True}

def audit(grids,rows):
    g,d=a.g,grids[shore.R40]
    all_r40=[p for p in rows if shore.R40 in (p["from_id"],p["to_id"])]
    REQUIRE(all_r40==[shore.EXCLUDED[0],shore.SOURCE_ROW,shore.EXCLUDED[2]],"R40 fonte mudou.")
    REQUIRE([g.tile_stack(d,p) for p in (HOME,SHORE,*WET)]==
        [(396,),(513,),(212,),(192,),(192,),(192,),(212,),(212,),(212,)] and
        [g.surface(d,p) for p in (HOME,SHORE,*WET)]==[0,0]+[7]*7 and len(set(WET))==6 and
        [g.walk(d,s).get(t) for s,t in ((HOME,SHORE),(SHORE,HOME))]==[3,3] and
        all((q[0]-p[0],q[1]-p[1])=={2:(0,1),4:(-1,0),6:(1,0),8:(0,-1)}[k]
          for p,q,k in zip((SHORE,*WET),(*WET,SHORE),DIRECTIONS,strict=True)),
        "Margem ou células costeiras fora da revisão.")
    return []

def mount(game,stage,rows,serialize):
    return gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)

def additional_files(game):
    for path,key in ((pond.RUBY,"native_pond_hm03_teaching_not_replayed"),(shore.RUBY,"native_r40_shore_no_water")):
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{path}")==PRIOR[key]["harness_git_blob"],
                "Referência de prova anterior divergiu.")
    return pond.additional_files(game)

def regional_pbs(ids):
    r,=ids
    return {a.LOCAL_PBS_METADATA:f"[{r:03d}]\nName = {SPEC[0][2]}\nOutdoor = true\n".encode()}

def preserve_tables(old,new,om,nm,ids):
    r,=ids
    REQUIRE(isinstance(old,list) and new==old and all(r not in (x[0],x[3]) for x in old) and
      set(nm)==set(om)|{r} and all(nm.get(k)==v for k,v in om.items()) and
      text(nm[r].attrs["@real_name"])==SPEC[0][2] and nm[r].attrs["@outdoor_map"] is True,
      "R40 isolada não pode abrir outras costuras ou alterar a base.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_R40_LOCAL_SURF_CONFIG_V1\n{token}\n{ids[0]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==10 and lines[:2]==["JOHTO_R40_LOCAL_SURF_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",p) for p in lines[2:]),"Wire inválido.")
    c,=ids
    watery=[i for q in WET for i in (c,*q,1)]+[c,*SHORE,0]
    expect=[[c,*HOME],[3,3],[c,*SHORE], [1,2,3,0],
      [1,1,2,1],watery,[6,8,1,14,0,0], [c,*HOME]]
    REQUIRE([list(map(int,l.split(","))) for l in lines[2:]]==expect,
       "Motor não comprovou recusa, aula, mar, retorno seco e ausência de progresso.")
    return {"native_surf_count":1,"native_ocean_distinct_tiles":6,"native_surf_distance_delta":8,
        "native_hm03_reused_and_taught":True,"cold_surfs_blocked":[1,2,3],"native_walk_steps":6,
        "native_step_callbacks":14,"synthetic_autosaves":0,"local_route_story_flags_changed":0,
        "no_connected_sea_maps":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto Surf costeiro não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
