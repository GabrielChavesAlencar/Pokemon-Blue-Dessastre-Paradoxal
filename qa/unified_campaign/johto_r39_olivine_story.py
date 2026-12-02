"""Original R38/R39/Olivine seams and exact Johto arrival handlers in isolation."""
import re,subprocess,sys
from qa.unified_campaign import johto_r39_olivine_native as coast
from qa.unified_campaign import johto_cianwood_gym_cold as prev
from server.ruby_marshal import text

a,gold,REQUIRE=coast.a,coast.gold,coast.REQUIRE
north=coast.prev
R38,R39,OLIVINE=north.R38,coast.R39,coast.OLIVINE
SPEC=(north.SPEC[0],*coast.SPEC)
SOURCE_ROW=[north.SOURCE_ROW,coast.SOURCE_ROW]
CONNECTION_COUNT=2
HOME,A,B,WAY39,C,D,WAYO=north.APRON,north.E38,north.E39,north.WAY,coast.R_EDGE,coast.O_EDGE,coast.WAY
LEGS=[21,12,27,16,16,27,12,21]
STEPS=sum(LEGS)+6
HARNESS="Data/blue-johto-r39-olivine-story.rb"
RUBY="qa/unified_campaign/JohtoR39OlivineStoryCheck.rb"
MODULE="JohtoR39OlivineStoryCheck"
SCHEMA=51
STATUS="WINDOWS_REGIONAL_JOHTO_R39_OLIVINE_AUTHORED_NATIVE_ARRIVALS_PASSED_NOT_RELEASE_APPROVED"
PHASES=("R38_OLIVINE_ARRIVAL_COLD_CONTROL","R38_NATIVE_TO_R39_STORY",
        "R39_NATIVE_TO_OLIVINE_STORY","OLIVINE_NATIVE_REENTRY_NO_DUPLICATION","R38_NATIVE_STORY_RETURN")
PRIOR={
    "only_seed_actual_route38_visit":{
       "run":46791544552,"job":143154975065,"commit":"50def7234409a8916fdde727dec3e71da2d96202",
       "harness":"qa/unified_campaign/JohtoEcruteakR38GateCheck.rb",
       "harness_git_blob":"82453f06ba0c19368f61ff60acd805c4d6ab1915"},
    "original_r38_r39_dry":{"run":46781563284,"job":143125275170,"commit":"4679a3c66154cde0dee6439b1846506716a8c06c",
       "harness":north.RUBY,"harness_git_blob":"1fe5f90418ddee8a128a78ed9d03f3c9925c5603"},
    "original_r39_olivine_dry":{"run":46784663795,"job":143131433534,"commit":"fac9325ec24b6988b78a375caefe1cda4188b227",
       "harness":coast.RUBY,"harness_git_blob":"493312ab617f5930ff2add4d1b03836d0bb15044"},
}
SCOPE={"route34_started_on_previously_verified_apron":False,
       "start_on_exact_r38_after_independently_proven_gate_not_replayed":True,
       "only_prior_story_flag_reconstituted":"route38_visited",
       "original_donor_maps_events_untouched":True,
       "qa_only_binding_to_actual_native_on_enter_map_not_an_imported_event":True,
       "actual_pinned_hooks":["route39","olivine_arrive"],"story_git_blob":prev.SOURCE_BLOB,
       "stock_script_git_blob":coast.SCRIPT_BLOB,"no_lighthouse_r40_hm03_cianwood_or_badges":True}

def audit(grids,rows):
    overlap=north.audit(grids,rows)+coast.audit(grids,rows)
    REQUIRE(overlap==list(range(21,28))+list(range(20,25)) and STEPS==158,
            "Os mapas originais ou percursos fixados mudaram.")
    return overlap

def mount(game,stage,rows,serialize):
    return gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)

def additional_files(game):
    for p in PRIOR.values():
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{p['harness']}")==p["harness_git_blob"],
                "Recibo de chegada fora das fontes fixadas.")
    rel="Data/Scripts.rxdata"
    REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==coast.SCRIPT_BLOB and
            a.ci.run_git(game,"hash-object","--no-filters",rel)==coast.SCRIPT_BLOB,
            "Movimento e MapFactory stock divergiram.")
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.SOURCE}")==prev.SOURCE_BLOB,
            "Callbacks regionais originais mudaram.")
    story=subprocess.run(["git","cat-file","blob",prev.SOURCE_BLOB],cwd=a.ci.ROOT,capture_output=True,
                         check=True,timeout=10).stdout
    REQUIRE(0<len(story)<16000 and b"def self.olivine_arrive" in story,"Fonte de chegada inválida.")
    out=a.story.checked_story(a.ci.ROOT,a.ci.run_git)
    del out["Data/blue-johto-well-azalea.rb"]
    return {**out,prev.SCRIPT:story}

def regional_pbs(ids):
    h,r,o=ids
    return {a.LOCAL_PBS_CONNECTIONS:f"{r},North,3,{h},South,0\n{r},South,0,{o},North,0\n".encode(),
            a.LOCAL_PBS_METADATA:"".join(f"[{i:03d}]\nName = {sp[2]}\nOutdoor = true\n"
                                       for i,sp in zip(ids,SPEC,strict=True)).encode()}

def preserve_tables(old,new,om,nm,ids):
    h,r,o=ids
    REQUIRE(isinstance(old,list) and isinstance(new,list) and new[:-2]==old and
            len(new)==len(old)+2 and not any({l[0],l[3]}&set(ids) for l in old) and
            all(len(l)==6 for l in new[-2:]) and
            [[l[0],text(l[1]),l[2],l[3],text(l[4]),l[5]] for l in new[-2:]]==
                [[r,"N",3,h,"S",0],[r,"S",0,o,"N",0]],"Mudou uma costura fora das duas originais.")
    REQUIRE(set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
            all(text(nm[i].attrs["@real_name"])==sp[2] and nm[i].attrs["@outdoor_map"] is True
                for i,sp in zip(ids,SPEC,strict=True)),"Metadados originais alterados.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_R39_OLIVINE_STORY_CONFIG_V1\n{token}\n{','.join(map(str,ids))}\n".encode()

def proof(raw,token,ids):
    h,r,o=ids
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==12 and ls[:2]==["JOHTO_R39_OLIVINE_STORY_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    expected=[[h,*HOME],LEGS,[r,*WAY39,o,*WAYO],
        [h,r,*B,r,o,*D,o,r,*C,r,o,*D,o,r,*C,r,h,*A],
        [1,1,2,1,1,0,2,0,1,0],
        [0,0],[1,1,1,0],[2,0],[h,*HOME],[STEPS,STEPS,0,0]]
    REQUIRE([list(map(int,x.split(","))) for x in ls[2:]]==expected,
        "Chegadas, recusas, passos ou flags não correspondem.")
    return {"native_original_crossings":6,"native_walk_callbacks":STEPS,"synthetic_autosaves":0,
        "prior_flags_reconstituted":["route38_visited"],"original_story_callbacks_succeeded_once":["route39","olivine_arrive"],
        "native_reentry_refusals":{"route39":2,"olivine_arrive":1},"no_other_flags_items_badges_or_warps":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto chegada Olivine não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
