"""Native Olivine marked gym exterior: authored geometry, genuine cold Jasmine gate."""
import re
import subprocess
import sys

from qa.unified_campaign import johto_olivine_harbor_walk as prev
from server.ruby_marshal import loads, text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
CITY,SPEC=prev.CITY,prev.SPEC
SOURCE_ROW=None
CONNECTION_COUNT=0
HOME,THRESHOLD,PORCH=prev.HOME,(12,12),(12,13)
CALL="BlueJohtoJasmine.gym_entrance"
SOURCE="scripts/regions/JohtoJasmine.rb"
SOURCE_BLOB="38342562ff99802261e2b9b36eaf3052ef697b28"
SCRIPT="Data/blue-johto-olivine-jasmine-qa.rb"
RUBY="qa/unified_campaign/JohtoOlivineGymColdCheck.rb"
HARNESS="Data/blue-johto-olivine-gym-cold.rb"
MODULE="JohtoOlivineGymColdCheck"
SCHEMA=43
STATUS="WINDOWS_REGIONAL_JOHTO_OLIVINE_NATIVE_GYM_FRONTAGE_COLD_JASMINE_REFUSAL_PASSED_NOT_RELEASE_APPROVED"
PHASES=("OLIVINE_GYM_NATIVE_APPROACH","OLIVINE_GYM_NATIVE_COLD_GATE","OLIVINE_GYM_NATIVE_DRY_RETURN")
PRIOR={"native_harbor_context_not_replayed":{"run":46787601028,"job":143141513454,"commit":"a9581f6bbb51873334a2f50e06f1876d23c69b8e",
       "harness_git_blob":"5ff4a03054bc2c4c803131f93f490977fa178b5a","marker":prev.STATUS}}
SCOPE={"route34_started_on_previously_verified_apron":False,
       "original_gym_facade_and_outside_threshold":THRESHOLD,"original_sidewalk":PORCH,
       "source_map_events_empty_qa_only_guard_at_threshold":True,"no_hgss_physical_lock_or_silver_scene_claim":True,
       "no_warp_no_interior_no_jasmine_battle_no_healing_or_storm_seed":True,
       "pinned_hgss_exterior_warp_only":{"map":"MAP_OLIVINE","gym":["MAP_OLIVINE_GYM",269,238],
           "zone_event_git_blob":"cd01a12eaa7fb6824db129e47dfb313bb15e8d5b"},
       "jasmine_source_git_blob":SOURCE_BLOB,"remaining_campaign_blockers":prev.SCOPE["campaign_landmarks_missing"]}

def audit(grids,rows):
    prev.audit(grids,rows)
    g,d=a.g,grids[CITY]
    REQUIRE([g.tile_stack(d,p) for p in ((11,12),THRESHOLD,(13,12),(12,11),PORCH)]==
        [(2067,764),(764,),(2069,764),(2060,764),(764,)] and
        all(not g.allows(d,p,0) for p in ((11,12),(13,12),(12,11))) and
        [g.walk(d,p,(THRESHOLD,)).get(q) for p,q in ((HOME,PORCH),(PORCH,HOME))]==[13,13] and
        g.walk(d,PORCH).get(THRESHOLD)==1,"Fachada ou percurso do ginásio mudou.")
    return []

def mount(game,stage,rows,serialize):
    payload,before,ids,widths=gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)
    c,=ids
    rel=f"Data/Map{c:03d}.rxdata"
    m=loads(payload[rel]); prior={k:v for k,v in m.attrs.items() if k!="@events"}
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    p=page(script=CALL,touch=True)
    REQUIRE(p.attrs["@trigger"]==1 and
        [o.attrs["@code"] for o in p.attrs["@list"]]==[355,0],"Gatilho de QA divergente.")
    m.attrs["@events"][1]=ruby("RPG::Event",id=1,name=b"JH_OLIVINE_GYM_COLD_QA",
                                 x=THRESHOLD[0],y=THRESHOLD[1],pages=[p])
    payload[rel]=marshal(m,classes)
    verified=loads(payload[rel])
    REQUIRE(verified==m and {k:v for k,v in verified.attrs.items() if k!="@events"}==prior,
        "A fachada não pode mudar fora do único gatilho de QA.")
    return payload,before,ids,widths

def additional_files(_game):
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{SOURCE}")==SOURCE_BLOB and
        a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==
             PRIOR["native_harbor_context_not_replayed"]["harness_git_blob"],
        "Origem Jasmine ou recibo anterior fora da revisão.")
    data=subprocess.run(["git","cat-file","blob",SOURCE_BLOB],cwd=a.ci.ROOT,check=True,
                        capture_output=True,timeout=10).stdout
    REQUIRE(len(data)<16000 and b"def self.gym_entrance" in data,"Fonte Jasmine não encontrada.")
    out=a.story.checked_story(a.ci.ROOT,a.ci.run_git)
    del out["Data/blue-johto-well-azalea.rb"]
    return {**out,SCRIPT:data}

regional_pbs=prev.regional_pbs
preserve_tables=prev.preserve_tables

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_OLIVINE_GYM_COLD_CONFIG_V1\n{token}\n{ids[0]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1200 and raw.endswith(b"\n"),"Recibo inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==8 and lines[:2]==["JOHTO_OLIVINE_GYM_COLD_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),"Wire inválido.")
    c,=ids
    REQUIRE([list(map(int,l.split(","))) for l in lines[2:]]==
      [[c,*HOME],[13,1,1,1,1,13],[c,*THRESHOLD,0,c,*THRESHOLD,0],[2,2,0,0],
        [c,*HOME],[30,30,0,0]],"Recusa, passos ou preservação não comprovados.")
    return {"native_gym_door_guard_refusals":2,"native_walk_steps":30,"actual_johto_story_flags_written":0,
        "no_gym_access_or_warp":True,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto porta de Olivine não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
