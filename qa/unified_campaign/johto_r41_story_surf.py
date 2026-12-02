"""Original R40/R41 sea seam bound only after native stock movement to the real Route 41 story hook."""
import re,subprocess,sys
from qa.unified_campaign import johto_r40_r41_wet as ocean
from qa.unified_campaign import johto_r40_story_surf as prev

a,gold,REQUIRE=ocean.a,ocean.gold,ocean.REQUIRE
SPEC,SOURCE_ROW=ocean.SPEC,ocean.SOURCE_ROW
HOME,SHORE,BOARD,R40_EDGE,R41_EDGE,WAY=ocean.HOME,ocean.SHORE,ocean.BOARD,ocean.R40_EDGE,ocean.R41_EDGE,ocean.WAY
CONNECTION_COUNT=1
RUBY="qa/unified_campaign/JohtoRoute41StorySurfCheck.rb"
HARNESS="Data/blue-johto-r41-story-surf.rb"
HELPER="Data/blue-johto-r40-r41-v47-verified.rb"
MODULE="JohtoRoute41StorySurfCheck"
SCHEMA=53
STATUS="WINDOWS_REGIONAL_JOHTO_R41_NATIVE_SURF_ARRIVAL_STORY_PASSED_NOT_RELEASE_APPROVED"
PHASES=("R41_ORIGINAL_R40_DRY_APPROACH","R41_AUTHORED_AND_NATIVE_SURF_REFUSALS",
        "R41_FIRST_ORIGINAL_NATIVE_WATER_ARRIVAL","R41_ORIGINAL_NATIVE_WATER_REENTRY",
        "R41_ORIGINAL_NATIVE_R40_DRY_RETURN")
PRIOR={
 "route40_surf_started":{"run":46809089508,"job":143214474771,
     "commit":"765223aa037a5f5579858b1e55af5ec8dac7ea15","marker":prev.STATUS,
     "harness":prev.RUBY,"harness_git_blob":"2dd339689cd8fed3519fe6171bc395381a936a84"},
 "original_aquatic_border":{"run":46797019893,"job":143173541262,
     "commit":"e744d521dd7249570128a85b7bd3dd9cd953896e","marker":ocean.STATUS,
     "harness":ocean.RUBY,"harness_git_blob":"54006d70ae51c476193e70c903f33dfcf18525d0"},
 "hm03_item_only":prev.PRIOR["ecruteak_surf_rewarded"],"fog":prev.PRIOR["fog"]}
SCOPE={"route34_started_on_previously_verified_apron":False,"actual_r40_to_r41_original_aquatic_border":True,
       "only_prior_story_flag_reconstituted":"route40_surf_started","bag_HM03_and_johto_FOG_from_prior_receipts":True,
       "only_unchanged_route41_hook_can_set_route41_visited":True,
       "qa_binding_has_exact_original_MapFactory_caller_and_live_native_water_terrain":True,
       "reentry_duplicates_refused":True,"no_other_story_or_cianwood_pharmacy":True}
mount=ocean.mount
regional_pbs=ocean.regional_pbs
preserve_tables=ocean.preserve_tables

def additional_files(game):
    for p in PRIOR.values():
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{p['harness']}")==p["harness_git_blob"],
                "Prova anterior de Surf, Rota 40 ou Rota 41 mudou.")
    helper=subprocess.run(["git","cat-file","blob",PRIOR["original_aquatic_border"]["harness_git_blob"]],
        cwd=a.ci.ROOT,capture_output=True,check=True,timeout=10).stdout
    REQUIRE(0<len(helper)<12000 and b"module JohtoRoute40R41WetCheck" in helper,"Fonte da costura inválida.")
    return {**prev.additional_files(game),HELPER:helper}

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_R41_STORY_SURF_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    r,s=ids
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==13 and ls[:2]==["JOHTO_R41_STORY_SURF_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    expect=[[r,*HOME],[3,56,3,3,56,3],[0,0],[1,2,3,0],[1,1,2,1],
        [r,*R40_EDGE,2,s,*R41_EDGE,s,*R41_EDGE,8,r,*R40_EDGE]*2,
        [r,s,*R41_EDGE,s,r,*R40_EDGE]*2,[s,*WAY,1],[1,0,1,1,1,0],[r,*HOME],[6,124,1,130,0,0]]
    REQUIRE([list(map(int,x.split(","))) for x in ls[2:]]==expect,"Movimento, callback e retorno não comprovados.")
    return {"native_original_border_crossings":4,"native_r41_water_waypoint":WAY,
      "native_surf_distance":124,"native_total_step_callbacks":130,"story_route41_visited":True,
      "exact_unchanged_route41_callback_accepted_once":True,"native_r41_reentry_without_duplicate":True,
      "native_dry_r40_return":True,"synthetic_autosaves":0,"no_cianwood_flag_or_story":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto chegada da Rota 41 não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
