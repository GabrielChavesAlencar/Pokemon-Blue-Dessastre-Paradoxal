"""Native verified Lake of Rage StillWater approach and return; no story or actor."""
import re,subprocess,sys
from qa.unified_campaign import johto_r43_lake_shore as prev
from qa.unified_campaign import johto_r40_r41_wet as wet
from qa.unified_campaign import johto_ecruteak_r42_gate as source
from server.ruby_marshal import text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC=(prev.SPEC[1],)
CONNECTION_COUNT,SOURCE_ROW=0,None
HOME,SHORE,BOARD,WAY=(48,52),(47,50),(47,49),(44,40)
WATER=((47,49),(48,49),(48,48),(49,48),(49,47),(49,46),(49,45),(48,45),(48,44),
       (48,43),(48,42),(48,41),(47,41),(47,40),(46,40),(45,40),(44,40))
LEGS=[3,16,16,3]
RUBY="qa/unified_campaign/JohtoLakeStillWaterCheck.rb"
HARNESS="Data/blue-johto-lake-stillwater.rb"
MODULE="JohtoLakeStillWaterCheck"
SCHEMA=80
STATUS="WINDOWS_REGIONAL_JOHTO_LAKE_NATIVE_STILLWATER_APPROACH_AND_BANK_RETURN_PASSED_NOT_RELEASE_APPROVED"
PHASES=("LAKE_NATIVE_ORIGINAL_BANK_SETUP","LAKE_NATIVE_FIELD_FOG_HM_REFUSALS",
        "LAKE_NATIVE_STILLWATER_WAYPOINT","LAKE_NATIVE_STILLWATER_AND_DRY_RETURN")
PRIOR={**wet.PRIOR,"native_v79_exact_dry_bank":{
       "run":46863353472,"job":143400382294,"attempt":2,
       "commit":"251fc9d08e4cf13b37be56090eb61d81df896be7","marker":prev.STATUS,
       "harness_git_blob":"4af57900bf641a69edc367f78e350ed32cbfc7ad"}}
SCOPE={"route34_started_on_previously_verified_apron":False,"exact_lake_map_no_events_or_changes":True,
       "previously_native_visited_bank_v79":SHORE,"chosen_native_stillwater_clear_path":WATER,
       "water_waypoint_no_actor_coordinates_claimed":WAY,
       "authentic_hm03_used_after_three_case_refusals_and_only_regional_fog_reconstituted":True,
       "original_source_refs_for_future_encounter_only":{
         source.ORIGIN+"files/fielddata/eventdata/zone_event/085_T29.json":"27bfa4d5c98159e2032e0e6f0b15a8b249afca93",
         source.ORIGIN+"files/fielddata/script/scr_seq/scr_seq_0938_T29.s":"34f29d2fb58bf30af82bb0fc89c48186d746a192"},
       "source_actor_hgss_world_coordinates_not_donor_claim":[525,71],
       "no_genuine_shared_xy_transform_from_two_donor_house_landmarks":True,
       "no_lake_arrive_gyarados_lance_ready_marker_or_save":True}

def audit(grids,rows):
    g=a.g; m=grids[prev.LAKE]
    linked=[row for row in rows if prev.LAKE in (row["from_id"],row["to_id"])]
    REQUIRE(linked==[prev.SOURCE_ROW],"Não alterar costura do autor.")
    REQUIRE(g.tile_stack(m,HOME)==(398,) and g.tile_stack(m,SHORE)==(396,) and
        [g.walk(m,HOME).get(SHORE),g.walk(m,SHORE).get(HOME)]==[3,3] and
        len(WATER)==len(set(WATER))==17 and WATER[0]==BOARD and WATER[-1]==WAY and
        all(g.surface(m,p)==6 and g.tile_stack(m,p)==((316,) if i<2 else (288,))
            for i,p in enumerate(WATER)) and g.allows(m,SHORE,8),
        "O recorte não é mesma margem e água livre do autor.")
    path=(SHORE,*WATER)
    REQUIRE(all(abs(x-a0)+abs(y-b0)==1 for (x,y),(a0,b0) in zip(path,path[1:])),
            "A direção aquática não é passo cardinal.")
    return []

def mount(game,stage,rows,serialize):
    return gold.mount(game,stage,rows,serialize,specs=SPEC,check_geometry=audit,entry=HOME)

def additional_files(game):
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==
          PRIOR["native_v79_exact_dry_bank"]["harness_git_blob"],"Recibo da margem original mudou.")
    return wet.additional_files(game)

def regional_pbs(ids):
    return {a.LOCAL_PBS_METADATA:f"[{ids[0]:03d}]\nName = {SPEC[0][2]}\nOutdoor = true\n".encode("ascii")}

def preserve_tables(old,new,om,nm,ids):
    REQUIRE(new==old and not any(set(ids)&{row[0],row[3]} for row in old) and
            set(nm)==set(om)|set(ids) and all(nm.get(k)==v for k,v in om.items()) and
            text(nm[ids[0]].attrs["@real_name"])==SPEC[0][2] and nm[ids[0]].attrs["@outdoor_map"] is True,
            "Caminhada local não permite alterações em costuras nativas.")

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_LAKE_STILLWATER_CONFIG_V1\n{token}\n{ids[0]}\n".encode()


def proof(raw,token,ids):
    REQUIRE(len(raw)<=1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines(); l=ids[0]
    REQUIRE(len(ls)==11 and ls[:2]==["JOHTO_LAKE_STILLWATER_RESULT_V1",token] and
       all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    expected=[[l,*HOME],LEGS,[1,2,3,0],[1,1,2,1],[l,*BOARD,1,l,*SHORE,0],[l,*WAY,1,6],
              [17,16], [l,*HOME],[6,34,1,40,0,0]]
    REQUIRE([list(map(int,row.split(","))) for row in ls[2:]]==expected,"Surf, margem ou isolamento divergiram.")
    return {"native_free_stillwater_waypoint":WAY,"native_stop_before_any_actor":True,
            "native_dry_steps":6,"native_surf_units":34,"same_real_shore_exit":True,
            "no_lake_story_gyarados_release_or_save":True}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto Surf Lago da Fúria não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
