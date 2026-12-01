"""Real graphical battle loss and stock Goldenrod recovery in disposable regional QA."""
import re
import subprocess
import sys

from qa.unified_campaign import johto_goldenrod_center as center
from server.ruby_marshal import loads

gold=center.gold
a=gold.a
REQUIRE=a.REQUIRE
HARNESS="Data/blue-johto-goldenrod-blackout.rb"
RUBY="qa/unified_campaign/JohtoGoldenrodBlackoutCheck.rb"
CENTER_HARNESS=center.HARNESS
MODULE="JohtoGoldenrodBlackoutCheck"
SCHEMA=14
STATUS="WINDOWS_REGIONAL_JOHTO_GOLDENROD_NATIVE_BLACKOUT_RETURN_PASSED_NOT_RELEASE_APPROVED"
PRIOR={"goldenrod_center":{"run":46669824068,"commit":"57228e1083bfad03df9db91ad1e2a1d058c75ab6"}}
SCOPE={k:v for k,v in center.SCOPE.items()
       if k not in {"goldenrod_started_at_previously_verified_south_road","blackout_or_save_reload_tested"}}
SCOPE.update({
    "goldenrod_started_at_previously_verified_center_sidewalk":True,
    "intentional_synthetic_wild_battle_not_canonical_city_encounter":True,
    "city_encounter_added_to_map":False,
    "checkpoint_re_registered_by_physical_nurse_inside_same_run":True,
    "regional_story_flags_seeded":False,
    "stock_blackout_tested":True,
    "save_reload_tested":False,
})
PHASES=("GOLDENROD_BLACKOUT_REGISTER_CENTER","GOLDENROD_BLACKOUT_RETURN_TO_SIDEWALK",
        "GOLDENROD_BLACKOUT_NATIVE_EXIT_FRAME","GOLDENROD_BLACKOUT_NATIVE_BATTLE","GOLDENROD_BLACKOUT_END_CALLBACK",
        "GOLDENROD_BLACKOUT_VERIFY_RETURN","GOLDENROD_BLACKOUT_SCENE_CREATED","GOLDENROD_BLACKOUT_SCENE_START",
        "GOLDENROD_BLACKOUT_NATIVE_SENDOUT","GOLDENROD_BLACKOUT_FIGHT_COMMAND","GOLDENROD_BLACKOUT_UNKNOWN_CONFIRM",
        "GOLDENROD_BLACKOUT_BATTLE_NARRATION","GOLDENROD_BLACKOUT_SPLASH_MOVE","GOLDENROD_BLACKOUT_SPLASH_SELF_TARGET",
        "GOLDENROD_BLACKOUT_NATIVE_ROUND","GOLDENROD_BLACKOUT_END_SCENE")
LEGS=[1,6,7]
STEPS=sum(LEGS)


def mount(game,stage,rows,serialize):
    payload,before,ids,widths=center.mount(game,stage,rows,serialize)
    system=loads(payload[a.o.SYSTEM])
    system.attrs.update(dict(zip(("@start_map_id","@start_x","@start_y"),(ids[1],*center.STREET),strict=True)))
    payload[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(payload[a.o.SYSTEM])==system,"Início isolado de blackout incompatível.")
    return payload,before,ids,widths


def additional_files(game):
    return {**center.additional_files(game),
            CENTER_HARNESS:a.o.read(a.ci.ROOT,center.RUBY,limit=12_000)}


regional_pbs=center.regional_pbs
preserve_tables=center.preserve_tables


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token regional inválido.")
    return ("JOHTO_GOLDENROD_BLACKOUT_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode("ascii")


def proof(raw,token,ids):
    REQUIRE(len(raw)<1200 and raw.endswith(b"\n"),"Recibo blackout inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==12 and lines[:2]==["JOHTO_GOLDENROD_BLACKOUT_RESULT_V3",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),
            "Wire blackout inválido.")
    _,c,h=ids
    start,legs,checkpoint,outdoor,door_frame,loss,callback,current,restored,audit=(
        list(map(int,row.split(","))) for row in lines[2:])
    REQUIRE(start==[c,*center.STREET] and legs==LEGS and checkpoint==[h,*center.STANCE,8] and outdoor==start and
            door_frame==[*start,1,0,0] and
            len(loss)==10 and loss[:4]==[2,2,0,0] and loss[4:6]==[2,2] and
            2<=loss[6]<=12 and loss[7:9]==[8,8] and loss[9]==loss[6] and callback==[2,0,h,*center.STANCE,8,1] and
            current==checkpoint and restored==[2,0,0,0,1,1,8] and audit==[STEPS+1,STEPS,0,0],
            "Motor não comprovou dois desmaios, retorno no callback, cura e estado nativo.")
    return {"physical_walk_legs":LEGS,"native_walk_callbacks":STEPS,
            "native_step_callbacks_including_doorway_frame":STEPS+1,
            "native_doorway_frame_without_walk_distance":1,"native_battle_button_choices":loss[6],
            "native_ui_self_target_confirmations":loss[9],
            "stock_wild_battle_decision":2,"engine_player_party_hp_at_faint":loss[2:4],
            "engine_opponents_still_healthy":2,"stock_blackout_count_delta":1,"stock_wild_battles_lost_delta":1,
            "stock_money_loss_and_stat_delta":8,"real_post_battle_callback_returned_to_nurse_checkpoint":True,
            "native_recovered_same_two_party_members":True,"synthetic_autosaves":0}


if __name__ == "__main__":
    try:
        gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional blackout Goldenrod não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
