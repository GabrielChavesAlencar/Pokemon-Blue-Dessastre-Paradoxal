"""Exact original R42–Mahogany dry seam and authored Mahogany arrival in isolated QA."""
import re,subprocess,sys
from qa.unified_campaign import johto_mortar_east_exit as prev
from qa.unified_campaign import johto_ecruteak_r42_gate as access
from qa.unified_campaign import johto_r39_olivine_native as stock
from server.ruby_marshal import text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
R42,CITY=127,87
SPEC=(prev.SPEC[1],(87,"JOHTO_MAHOGANY_TOWN","Mahogany Original West Regional QA",(47,52),
      "8fbd7a06256ccfc26b48838e9b698e014e4bff88e305e920dd5cef0ca0237a60",
      "c25c8f842ffc136a8b867c4d9dd79ec5ef552ad128d20b14549ea1363f71057c"))
SOURCE_ROW=dict(from_id=87,from_edge="West",from_offset=0,to_id=127,to_edge="East",to_offset=0)
CONNECTION_COUNT=1
HOME,REDGE,MEDGE=(76,25),(81,31),(0,31)
WAY=(5,31)
LEGS=[11,5,5,11]
STEPS=sum(LEGS)+6
RUBY="qa/unified_campaign/JohtoR42MahoganyArrivalCheck.rb"
HARNESS="Data/blue-johto-r42-mahogany-arrival.rb"
MODULE="JohtoR42MahoganyArrivalCheck"
SCHEMA=77
STATUS="WINDOWS_REGIONAL_JOHTO_R42_MAHOGANY_NATIVE_DRY_BORDER_AND_ARRIVAL_ONCE_PASSED_NOT_RELEASE_APPROVED"
PHASES=("R42_MAHOGANY_NATIVE_ORIGINAL_APPROACH","R42_MAHOGANY_NATIVE_COLD_STORY_REFUSAL",
        "R42_MAHOGANY_NATIVE_AUTHORED_ARRIVAL","R42_MAHOGANY_NATIVE_REPEAT_AND_RETURN")
PRIOR={"route42_story":{"run":46854070622,"job":143365940332,
       "commit":"848f8118afea2fee113827673bcb58edf7851370","marker":access.STATUS,
       "harness":access.RUBY,"harness_git_blob":"f4402dac5ca438e19ac4ca50d73a63cf2c7eb100"},
       "r42_east_border_checked":{"run":46859908075,"job":143386140659,
       "commit":"b130e700def97f507aca3cf54b7947bfd8c6d0be","marker":prev.STATUS,
       "harness":prev.RUBY,"harness_git_blob":"22155d834e0e9b34c7e7a78cc44119ee99fa7cf0"}}
SCOPE={"route34_started_on_previously_verified_apron":False,
       "starts_at_exact_east_mouth_apron_from_v76_not_cave_replay":HOME,
       "only_route42_visited_reconstituted_from_v72":True,
       "no_altered_terrain_no_added_events_and_one_author_seam":SOURCE_ROW,
       "reached_true_city_road_stance":WAY,"chosen_reciprocal_dry_grass_lane":[REDGE,MEDGE],
       "arrival_binding_is_QA_only_exact_native_map_factory_no_fake_check":True,
       "control_cold_physical_boundary_open_story_flag_denied":True,
       "story_original_only_mahogany_arrive_no_r43_lake_trainer_items":access.STORY_BLOB}

def audit(grids,rows):
    r,c=(grids[i] for i in (R42,CITY)); g=a.g
    linked=[row for row in rows if {R42,CITY}&{row["from_id"],row["to_id"]}]
    REQUIRE(linked==[dict(from_id=131,from_edge="West",from_offset=48,to_id=127,to_edge="East",to_offset=0),
       SOURCE_ROW,dict(from_id=87,from_edge="East",from_offset=8,to_id=133,to_edge="West",to_offset=0),
       dict(from_id=87,from_edge="North",from_offset=0,to_id=131,to_edge="South",to_offset=0)],
       "As ligações originais não correspondem.")
    comp=g.walk(r,HOME,(prev.MOUTH,))
    pairs=g.edge_pairs(grids,SOURCE_ROW)
    dry=[(there,here) for there,here in pairs if here in comp and
        g.allows(r,here,4) and g.allows(c,there,2)]
    REQUIRE(dry==[((0,i),(81,i)) for i in range(22,33)] and
       all(g.tile_stack(r,(81,i))==g.tile_stack(c,(0,i))==(384,) for i in range(30,33)) and
       g.tile_stack(c,WAY)==(384,) and len(g.walk(c,MEDGE))==534 and
       [comp.get(REDGE),g.walk(c,MEDGE).get(WAY),g.walk(c,WAY).get(MEDGE),
        g.walk(r,REDGE,(prev.MOUTH,)).get(HOME)]==LEGS,
       "Não é a mesma via seca E/W do autor.")
    return list(range(22,33))

def mount(game,stage,rows,serialize):
    return gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)

def additional_files(game):
    for p in PRIOR.values():
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{p['harness']}")==p["harness_git_blob"],
                "Recibo de chegada fora das fontes fixadas.")
    rel="Data/Scripts.rxdata"
    REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==stock.SCRIPT_BLOB and
            a.ci.run_git(game,"hash-object","--no-filters",rel)==stock.SCRIPT_BLOB,
            "MapFactory stock mudou.")
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{access.STORY}")==access.STORY_BLOB,
            "Callback original mudou.")
    story=subprocess.run(["git","cat-file","blob",access.STORY_BLOB],cwd=a.ci.ROOT,capture_output=True,
                         check=True,timeout=10).stdout
    REQUIRE(0<len(story)<16000 and b"def self.mahogany_arrive" in story,"Fonte de chegada inválida.")
    out=a.story.checked_story(a.ci.ROOT,a.ci.run_git)
    del out["Data/blue-johto-well-azalea.rb"]
    return {**out,access.SCRIPT:story}

def regional_pbs(ids):
    r,c=ids
    return {a.LOCAL_PBS_CONNECTIONS:f"{c},West,0,{r},East,0\n".encode("ascii"),
            a.LOCAL_PBS_METADATA:"".join(f"[{i:03d}]\nName = {sp[2]}\nOutdoor = true\n"
                                       for i,sp in zip(ids,SPEC,strict=True)).encode("ascii")}

def preserve_tables(old,new,om,nm,ids):
    r,c=ids
    REQUIRE(isinstance(old,list) and isinstance(new,list) and new[:-1]==old and
            len(new)==len(old)+1 and not any({l[0],l[3]}&set(ids) for l in old) and len(new[-1])==6 and
            [new[-1][0],text(new[-1][1]),new[-1][2],new[-1][3],text(new[-1][4]),new[-1][5]]==
                [c,"W",0,r,"E",0],"Não alterar costuras globais.")
    REQUIRE(set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
            all(text(nm[i].attrs["@real_name"])==sp[2] and nm[i].attrs["@outdoor_map"] is True
                for i,sp in zip(ids,SPEC,strict=True)),"Metadados originais alterados.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_R42_MAHOGANY_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    r,c=ids
    REQUIRE(len(raw)<1300 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==11 and ls[:2]==["JOHTO_R42_MAHOGANY_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",x) for x in ls[2:]),"Wire inválido.")
    expect=[[r,*HOME],LEGS,[c,*WAY],[r,c,*MEDGE,c,r,*REDGE]*3,[0,1,0],[1,1,0],[1,0],
            [r,*HOME],[STEPS,STEPS,0,0,0]]
    REQUIRE([list(map(int,x.split(","))) for x in ls[2:]]==expect,"Borda, estado ou volta não corresponde.")
    return {"native_reciprocal_author_crossings":6,"mahogany_original_first_arrival_once":True,
            "physical_cold_visit_no_story":True,"native_city_west_road":WAY,"native_steps":STEPS,
            "synthetic_saves":0,"no_r43_or_release":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto chegada Mahogany não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
