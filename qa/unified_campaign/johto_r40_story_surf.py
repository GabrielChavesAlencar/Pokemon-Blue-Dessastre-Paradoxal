"""Original Olivine/Route40 dry seam with bounded native Surf and project start."""
import re,subprocess,sys
from qa.unified_campaign import johto_r40_local_surf as wave
from qa.unified_campaign import johto_r39_olivine_story as prev

shore=wave.shore
a,gold,REQUIRE=shore.a,shore.gold,shore.REQUIRE
SPEC,SOURCE_ROW=shore.SPEC,shore.SOURCE_ROW
CONNECTION_COUNT=1
HOME,CE,RE,SHORE,WATER=shore.HOME,shore.CE,shore.RE,shore.SHORE,shore.WATER
WAY=(47,37)
RUBY="qa/unified_campaign/JohtoRoute40StorySurfCheck.rb"
HARNESS="Data/blue-johto-r40-story-surf.rb"
HELPER="Data/blue-johto-r40-surf-v46-verified.rb"
MODULE="JohtoRoute40StorySurfCheck"
SCHEMA=52
STATUS="WINDOWS_REGIONAL_JOHTO_OLIVINE_ROUTE40_NATIVE_SURF_START_PASSED_NOT_RELEASE_APPROVED"
PHASES=("OLIVINE_R40_STORY_DRY_APPROACH","R40_EXACT_STORY_AND_NATIVE_FIELD_REFUSALS",
        "R40_NATIVE_SURF_AND_AUTHORED_START","R40_NATIVE_REACH_AND_DISEMBARK","R40_OLIVINE_STORY_RETURN")
PRIOR={
  "olivine_visited":{"run":46807712727,"job":143209811246,"commit":"53f52c5f2a3768f64b617cd251aa465818185179",
    "harness":prev.RUBY,"harness_git_blob":"4119fb3d8843737dcd5a4c064e728fd821ee7bcb","marker":prev.STATUS},
  "ecruteak_surf_rewarded":{"run":46774857492,"job":143097578198,"commit":"75201c3fe1dc6e2a873075e9395074c52873e3b1",
    "harness":"qa/unified_campaign/JohtoEcruteakTheaterSurfCheck.rb",
    "harness_git_blob":"353e601e170389b8d6469b7e96540ce5ab4c4d90"},
  "fog":{"run":46767090158,"job":143070581895,"commit":"ec40636570cb16a533b18dfaa2ed4b5d625debbc",
    "harness":"qa/unified_campaign/JohtoEcruteakMortyCheck.rb","harness_git_blob":"7bb85c12624bafdd82e6ceaf5944b3b5c70963e1"},
  "dry_original_border":{"run":46793336592,"job":143161097314,"commit":"614e9c0b08d8d135556d75f9d61e0543bdac9962",
    "harness":shore.RUBY,"harness_git_blob":"0257778474999baa2aea3778b5307ab703db8478","marker":shore.STATUS},
  "stock_surf_helper":{"run":46795252147,"job":143167656665,"commit":"e696a71f42d16859d9f975082d5fe4afd6b6165a",
    "harness":wave.RUBY,"harness_git_blob":"cbcd74d4bfe85c9aad56d7db32c5b808dcd5cc9e","marker":wave.STATUS}
}
SCOPE={"route34_started_on_previously_verified_apron":False,"starts_in_original_olivine":True,
       "prior_exact_only":["olivine_visited","ecruteak_surf_rewarded","bag.HM03","johto.FOG"],
       "two_static_source_denials_separate_from_native_surf_attempts":True,
       "qa_only_binding_after_native_board_not_a_map_event":True,"native_hm03_education_replayed_locally":True,
       "story_git_blob":prev.prev.SOURCE_BLOB,"only_original_route40_surf_started_added":True,
       "original_maps_and_only_dry_olivine_r40_seam_unchanged":True,"no_r41_lighthouse_medicine_or_cianwood":True}

def audit(grids,rows):
    shore.audit(grids,rows)
    wave.audit({shore.R40:grids[shore.R40]},rows)
    return []

def mount(game,stage,rows,serialize):
    return gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)

def additional_files(game):
    for p in PRIOR.values():
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{p['harness']}")==p["harness_git_blob"],
                "Recibo anterior de Olivine, Fog ou Surf mudou.")
    def checked_blob(pin):
        raw=subprocess.run(["git","cat-file","blob",pin],cwd=a.ci.ROOT,capture_output=True,check=True,timeout=10).stdout
        REQUIRE(0<len(raw)<16000,"Fonte de QA fora do limite.")
        return raw
    earlier=wave.additional_files(game)
    for key,blob in prev.additional_files(game).items():
        if key in earlier: REQUIRE(earlier[key]==blob,"Fonte regional compartilhada divergiu.")
        earlier[key]=blob
    return {**earlier,HELPER:checked_blob(PRIOR["stock_surf_helper"]["harness_git_blob"])}

regional_pbs=shore.regional_pbs
preserve_tables=shore.preserve_tables

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_R40_STORY_SURF_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    c,r=ids
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==13 and ls[:2]==["JOHTO_R40_STORY_SURF_RESULT_V1",token] and
      all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    expect=[[c,*HOME],shore.LEGS,[c,*CE,4,r,*RE],[r,*RE,6,c,*CE],[c,r,*RE,r,c,*CE],
            [0,0],[1,2,3,0],[1,1,2,1],
            [r,*WATER,1,r,*WAY,1,r,*SHORE,0],[1,1,1,0,0,2,1],[120,4,1,124,0,0]]
    REQUIRE([list(map(int,x.split(","))) for x in ls[2:]]==expect,"Passos, permissões e início real divergiram.")
    return {"native_dry_border_crossings":2,"native_surf_started":True,"story_route40_surf_started":True,
      "starts_after_real_native_surf_at":WATER,"native_surf_distance":4,"native_dry_steps":120,
      "native_total_step_callbacks":124,"synthetic_autosaves":0,"no_route41_or_cianwood_story":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto início da Rota 40 não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
