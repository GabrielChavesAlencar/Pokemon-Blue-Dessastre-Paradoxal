"""Original Cianwood Gym exterior and native scaffold Chuck eligibility refusal."""
import re
import subprocess
import sys

from qa.unified_campaign import johto_cianwood_center_native as prev
from server.ruby_marshal import loads, text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
CITY,SPEC=prev.CITY,prev.SPEC
SOURCE_ROW=None
CONNECTION_COUNT=0
HOME,THRESHOLD,PORCH=prev.HOME,(15,35),(15,36)
CALL="BlueJohtoOlivineCianwood.chuck"
SOURCE="scripts/regions/JohtoOlivineCianwood.rb"
SOURCE_BLOB="695c2bc623eed2cb3458f2839834bb4c7c3547a0"
SCRIPT="Data/blue-johto-cianwood-chuck-qa.rb"
RUBY="qa/unified_campaign/JohtoCianwoodGymColdCheck.rb"
HARNESS="Data/blue-johto-cianwood-gym-cold.rb"
MODULE="JohtoCianwoodGymColdCheck"
SCHEMA=50
STATUS="WINDOWS_REGIONAL_JOHTO_CIANWOOD_NATIVE_GYM_FRONTAGE_COLD_CHUCK_REFUSAL_PASSED_NOT_RELEASE_APPROVED"
PHASES=("CIANWOOD_GYM_NATIVE_APPROACH","CIANWOOD_GYM_NATIVE_COLD_GATE","CIANWOOD_GYM_NATIVE_DRY_RETURN")
PRIOR={"native_center_context_not_replayed":{"run":46800618999,"job":143192171906,"attempt":2,
       "commit":"221dc00a8226736ad6796a64530878a8e8cfb650",
       "harness_git_blob":"2cf4a9bd11c94419a86aa9351a7cf42869a9e05c","marker":prev.STATUS},
       "regional_fog_only_reconstituted":prev.prev.PRIOR["native_morty_context_not_seeded"]}
SCOPE={"route34_started_on_previously_verified_apron":False,
       "original_gym_facade_outside_threshold":THRESHOLD,"original_sidewalk":PORCH,
       "source_map_events_empty_single_qa_only_guard_not_a_canonical_door":True,
       "no_warp_no_interior_no_chuck_actor_battle_storm_or_medicine":True,
       "two_eligibility_refusals":["no_regional_progress","only_previously_verified_fog"],
       "no_waterfall_or_arrival_flags_seeded":True,
       "pinned_hgss_references_only":{
         "072_T24.json":{"git_blob":"b063e77d4555a6e4f1570f1d9ce2c5a51c83164e","canonical_gym_exterior_warp":[172,357]},
         "135_T24GYM0101.json":{"git_blob":"0bc18aee22c403dcc15448630167a202f3611b0c",
                              "canonical_winch":[10,2],"canonical_chuck":[13,10],"canonical_exit":[13,19]},
         "scr_seq_0877_T24GYM0101.s":{"git_blob":"9c41fce98ecc8ded6fbd3f5bf31420698759bee3"}},
       "project_chuck_source_git_blob":SOURCE_BLOB}

def audit(grids,rows):
    g,d=a.g,grids[CITY]
    REQUIRE([r for r in rows if CITY in (r["from_id"],r["to_id"])]==[prev.prev.SOURCE_ROW],
            "Fonte de Cianwood mudou.")
    REQUIRE([g.tile_stack(d,p) for p in ((14,35),THRESHOLD,(16,35),(15,34),PORCH)]==
        [(2067,513),(513,),(2069,513),(2060,513),(513,)] and
        all(not g.allows(d,p,0) for p in ((14,35),(16,35),(15,34))) and
        [g.walk(d,p,(THRESHOLD,)).get(q) for p,q in ((HOME,PORCH),(PORCH,HOME))]==[19,19] and
        g.walk(d,PORCH).get(THRESHOLD)==1,"Fachada original ou passeio do ginásio mudou.")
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
    m.attrs["@events"][1]=ruby("RPG::Event",id=1,name=b"JH_CIANWOOD_GYM_COLD_QA",
                                 x=THRESHOLD[0],y=THRESHOLD[1],pages=[p])
    payload[rel]=marshal(m,classes)
    verified=loads(payload[rel])
    REQUIRE(verified==m and {k:v for k,v in verified.attrs.items() if k!="@events"}==prior,
        "A fachada não pode mudar fora do único gatilho de QA.")
    return payload,before,ids,widths

def additional_files(_game):
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{SOURCE}")==SOURCE_BLOB and
        a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==
             PRIOR["native_center_context_not_replayed"]["harness_git_blob"],
        "Origem Chuck ou recibo anterior fora da revisão.")
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse","HEAD:qa/unified_campaign/JohtoEcruteakMortyCheck.rb")==
        PRIOR["regional_fog_only_reconstituted"]["harness_git_blob"],"Prova Fog original mudou.")
    data=subprocess.run(["git","cat-file","blob",SOURCE_BLOB],cwd=a.ci.ROOT,check=True,
                        capture_output=True,timeout=10).stdout
    REQUIRE(len(data)<16000 and b"def self.chuck" in data,"Fonte Chuck não encontrada.")
    out=a.story.checked_story(a.ci.ROOT,a.ci.run_git)
    del out["Data/blue-johto-well-azalea.rb"]
    return {**out,SCRIPT:data}

def regional_pbs(ids):
    c,=ids
    return {a.LOCAL_PBS_METADATA:f"[{c:03d}]\nName = {SPEC[0][2]}\nOutdoor = true\n".encode()}

def preserve_tables(old,new,om,nm,ids):
    c,=ids
    REQUIRE(isinstance(old,list) and new==old and not any(c in (r[0],r[3]) for r in old) and
       set(nm)==set(om)|{c} and all(nm.get(k)==v for k,v in om.items()) and
       text(nm[c].attrs["@real_name"])==SPEC[0][2] and nm[c].attrs["@outdoor_map"] is True,
       "O ensaio de Cianwood não pode editar outras áreas.")


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_CIANWOOD_GYM_COLD_CONFIG_V1\n{token}\n{ids[0]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1200 and raw.endswith(b"\n"),"Recibo inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==8 and lines[:2]==["JOHTO_CIANWOOD_GYM_COLD_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),"Wire inválido.")
    c,=ids
    REQUIRE([list(map(int,l.split(","))) for l in lines[2:]]==
      [[c,*HOME],[19,1,1,1,1,19],[c,*THRESHOLD,0,c,*THRESHOLD,0],[2,2,0,1],
        [c,*HOME],[42,42,0,0]],"Recusa, passos ou preservação não comprovados.")
    return {"project_chuck_eligibility_refusals_on_qa_trigger":2,"native_walk_steps":42,"original_gym_threshold_reached_twice":True,
        "actual_johto_story_flags_written":0,"only_verified_fog_witness_seed":True,
        "no_gym_access_or_warp":True,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto fachada de Cianwood não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
