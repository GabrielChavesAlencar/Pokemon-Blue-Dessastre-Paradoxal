"""Native Route41-to-Cianwood ocean return/dock and genuine one-shot arrival."""
import re,subprocess,sys
from qa.unified_campaign import johto_cianwood_r41_dock as dock
from qa.unified_campaign import johto_r41_story_surf as prev

a,gold,REQUIRE=dock.a,dock.gold,dock.REQUIRE
SPEC,SOURCE_ROW=dock.SPEC,dock.SOURCE_ROW
HOME,SHORE,BOARD=dock.HOME,dock.SHORE,dock.BOARD
CITY_EDGE,R41_EDGE,WAY=dock.CITY_EDGE,dock.R41_EDGE,dock.WAY
CONNECTION_COUNT=1
RUBY="qa/unified_campaign/JohtoCianwoodStoryArrivalCheck.rb"
HARNESS="Data/blue-johto-cianwood-story-arrival.rb"
DOCK_HELPER="Data/blue-johto-cianwood-r41-v48-verified.rb"
MODULE="JohtoCianwoodStoryArrivalCheck"
SCHEMA=54
STATUS="WINDOWS_REGIONAL_JOHTO_CIANWOOD_NATIVE_DOCK_AND_AUTHORED_ARRIVAL_PASSED_NOT_RELEASE_APPROVED"
PHASES=("CIANWOOD_STORY_ORIGINAL_DOCK_APPROACH","CIANWOOD_STORY_AUTHORED_AND_NATIVE_REFUSALS",
        "CIANWOOD_STORY_R41_NATIVE_OUTBOUND_WATER","CIANWOOD_STORY_NATIVE_LANDING_AND_AUTHORED_ARRIVAL",
        "CIANWOOD_STORY_DRY_RETURN_AND_ONESHOT_CONTROL")
PRIOR={
 "route41_visited":{"run":46811185236,"job":143221511768,"commit":"6a3d5febf42a89d0d8f1e89cf03743a3d118fc6e",
   "marker":prev.STATUS,"harness":prev.RUBY,"harness_git_blob":"1988f6a03c5b4b0729bf34b35be74e416f25f134"},
 "original_dock":{"run":46799152601,"job":143180820864,"commit":"f5e7a576a9d7bfa9d43ccbc6eb0e027b65d4dc48",
   "marker":dock.STATUS,"harness":dock.RUBY,"harness_git_blob":"3bd66890e784f773b7711d6141fda9277832444a"},
 "hm03_item_only":prev.PRIOR["hm03_item_only"],"fog":prev.PRIOR["fog"]}
SCOPE={"route34_started_on_previously_verified_apron":False,"starts_on_original_dry_dock_not_a_continuous_ocean_campaign":True,
       "only_prior_story_flag_reconstituted":"route41_visited","hm03_and_regional_fog_witness_reconstituted":True,
       "native_original_ocean_edge_both_ways_and_disembark_before_qa_arrival_binding":True,
       "one_shot_direct_source_control_separate_from_physical_landing":True,
       "unchanged_donors_and_no_imported_map_event_or_warp":True,
       "no_pharmacy_medicine_chuck_lighthouse_or_other_story_flags":True}
mount=dock.mount
regional_pbs=dock.regional_pbs
preserve_tables=dock.preserve_tables

def additional_files(game):
    for p in PRIOR.values():
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{p['harness']}")==p["harness_git_blob"],
                "Prova anterior da Rota 41, cais, Fog ou ferramenta mudou.")
    helper=subprocess.run(["git","cat-file","blob",PRIOR["original_dock"]["harness_git_blob"]],
        cwd=a.ci.ROOT,capture_output=True,check=True,timeout=10).stdout
    REQUIRE(0<len(helper)<12000 and b"module JohtoCianwoodR41DockCheck" in helper,"Fonte do cais inválida.")
    return {**prev.additional_files(game),DOCK_HELPER:helper}

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_CIANWOOD_STORY_ARRIVAL_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    c,r=ids
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==14 and ls[:2]==["JOHTO_CIANWOOD_STORY_ARRIVAL_RESULT_V1",token] and
      all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    expect=[[c,*HOME],[5,2,3,3,2,5],[0],[1,2,3,0],[1,1,2,1],
        [c,*CITY_EDGE,6,r,*R41_EDGE],[r,*WAY,1],[r,*R41_EDGE,4,c,*CITY_EDGE],
        [c,r,*R41_EDGE,r,c,*CITY_EDGE],[c,*SHORE,0],[1,0,1,1,1,0,c,*HOME],[10,14,1,24,0,0]]
    REQUIRE([list(map(int,x.split(","))) for x in ls[2:]]==expect,"Travessia, cais e chegada original não comprovados.")
    return {"native_original_border_crossings":2,"native_cianwood_dock_landing":SHORE,
       "story_cianwood_visited_after_native_disembark":True,"prior_exact_route41_visited_only":True,
       "actual_original_welcome_messages":1,"repeat_source_call_refused":True,"native_surf_distance":14,
       "native_total_step_callbacks":24,"synthetic_autosaves":0,"pharmacy_or_medication_progress":False}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto chegada de Cianwood não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
