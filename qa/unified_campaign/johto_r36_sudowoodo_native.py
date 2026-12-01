"""Exact regional adapter trial: real flee, loss and KO, then physical south lane."""
import re
import subprocess
import sys
from copy import deepcopy

from qa.unified_campaign import johto_r36_sudowoodo_preflight as pre
from server.ruby_marshal import loads

gold=pre.gold
a=pre.a
REQUIRE=a.REQUIRE
SPEC=pre.SPEC
HOME=pre.HOME
STANCE=pre.STANCE
FAR=(37,9)
LEGS=[25,2,2,25]
STEPS=sum(LEGS)
SOURCE_ROW=None
CONNECTION_COUNT=0
ADAPTER="scripts/regions/JohtoR36SudowoodoNative.rb"
ADAPTER_BLOB="fdca53c9e6eaab7d459b2ade3ebfbeb59d40df51"
ADAPTER_TARGET="Data/blue-johto-r36-sudowoodo-adapter.rb"
HARNESS="Data/blue-johto-r36-sudowoodo-native.rb"
RUBY="qa/unified_campaign/JohtoR36SudowoodoNativeCheck.rb"
MODULE="JohtoR36SudowoodoNativeCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_SUDOWOODO_NATIVE_FLEE_LOSS_AND_KO_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=23
PRIOR={"original_api_gap":{"run":46712786873,"commit":"f2f7164bf645d12eb5beb1f8bb38301ad444e166"}}
PHASES=("R36_SUDOWOODO_NATIVE_NEAR_TREE","R36_SUDOWOODO_NATIVE_NO_PARTY","R36_SUDOWOODO_NATIVE_SKIP_OFF",
        "R36_SUDOWOODO_NATIVE_RUN","R36_SUDOWOODO_NATIVE_LOSS","R36_SUDOWOODO_NATIVE_KO",
        "R36_SUDOWOODO_NATIVE_STOCK_SCENE","R36_SUDOWOODO_NATIVE_STOCK_COMMAND","R36_SUDOWOODO_NATIVE_STOCK_OUTCOME",
        "R36_SUDOWOODO_NATIVE_SOUTH_LANE_WALK_AND_RETURN")
SCOPE={**{k:v for k,v in pre.SCOPE.items() if k!="sudowoodo_watering_battle_or_capture_tested"},
       "adapter_isolated_not_installed_in_release":True,
       "legacy_alias_global_added":False,"stock_wild_battle_runtime_changed":False,
       "escaped_or_lost_native_battle_tested":True,
       "sudowoodo_watering_animation_tested":False,
       "native_sudowoodo_ko_tested":True,"native_sudowoodo_capture_tested":False,
       "qa_canlose_rule_only_for_native_loss_without_blacking_out":True,
       "route36_east_side_or_ecruteak_playability_validated":False,
       "only_south_lane_opened_north_fence_and_seams_still_closed":True}


def mount(game,stage,rows,serialize):
    payload,before,ids,widths=pre.mount(game,stage,rows,serialize)
    n,=ids
    rel=f"Data/Map{n:03d}.rxdata"
    obj=loads(payload[rel])
    pre_attrs=deepcopy(obj.attrs)
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    actor=obj.attrs["@events"][1]
    active=actor.attrs["@pages"][0]
    def op(code,depth,*params):
        return ruby("RPG::EventCommand",code=code,indent=depth,parameters=list(params))
    active.attrs["@list"]=[
        op(111,0,12,pre.SCRIPT.encode("ascii")),op(123,1,b"A",0),
        op(0,1),op(412,0),op(0,0)]
    # Blank second page uses stock self-switch A. No injected movement or flag.
    cleared=page(script="nil")
    cleared.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"A"})
    cleared.attrs.update({"@list":[op(0,0)],"@through":True})
    actor.attrs["@pages"].append(cleared)
    REQUIRE(all(v==obj.attrs[k] for k,v in pre_attrs.items() if k!="@events") and
            obj.attrs["@events"][2]==pre_attrs["@events"][2],"O evento alterou mapa ou a grade norte.")
    terrain=deepcopy(obj)
    terrain.attrs["@events"]={}
    grid=a.g.Ground(terrain,loads(payload[a.o.TILES]))
    REQUIRE([a.g.walk(grid,STANCE,(pre.FENCE,)).get(FAR),a.g.walk(grid,FAR,(pre.FENCE,)).get(STANCE),
             a.g.walk(grid,STANCE,(pre.FENCE,pre.ACTOR)).get(HOME)]==LEGS[1:] and
            all(a.g.allows(grid,p,0) for p in (STANCE,pre.ACTOR,FAR)),"Faixa liberada não corresponde ao chão original.")
    payload[rel]=marshal(obj,classes)
    REQUIRE(loads(payload[rel])==obj,"Páginas do evento não serializaram.")
    return payload,before,ids,widths


def additional_files(game):
    script=pre.additional_files(game)
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{ADAPTER}")==ADAPTER_BLOB,"Adaptador Johto mudou.")
    raw=subprocess.run(["git","cat-file","blob",ADAPTER_BLOB],cwd=a.ci.ROOT,capture_output=True,
                       check=True,timeout=10).stdout
    REQUIRE(0<len(raw)<4000 and b"WildBattle.start_core(species,level)" in raw,"Adaptador regional inválido.")
    return {**script,ADAPTER_TARGET:raw}


regional_pbs=pre.regional_pbs
preserve_tables=pre.preserve_tables


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token regional inválido.")
    return ("JOHTO_R36_SUDOWOODO_NATIVE_CONFIG_V1\n"+token+"\n"+str(ids[0])+"\n").encode("ascii")


def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo da batalha inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==12 and ls[:2]==["JOHTO_R36_SUDOWOODO_NATIVE_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),
            "Wire da batalha inválido.")
    rows=[list(map(int,line.split(","))) for line in ls[2:]]
    n,=ids
    REQUIRE(rows[:5]==[[n,*HOME],LEGS,[0,0,0,0],[0,0,0,0],[3,3,0,0]] and
            rows[5:7]==[[2,2,0,1],[1,1,1,0]] and
            rows[7:]==[[0,0,0,0,1],[n,*FAR,1,1],[n,*HOME,STEPS,STEPS,0,1]],
            "O motor não comprovou corrida, derrota, KO, switch e passagem reais.")
    return {"native_sudowoodo_battle_decisions":[3,2,1],"native_wild_encounter_species":"SUDOWOODO",
            "native_wild_encounter_level":20,"native_flee_left_hold_closed":True,
            "native_loss_left_hold_closed":True,"native_sudowoodo_foe_ko":True,"native_capture":False,
            "synthetic_no_party_or_debug_wins_rejected":2,"native_player_touch_transfers":0,
            "actual_stock_event_self_switch_after_ko":True,"native_steps_through_unblocked_lane":4,
            "native_walk_steps":STEPS,"squirtbottle_qty_after":1,"synthetic_autosaves":0}


if __name__=="__main__":
    try:
        gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional Sudowoodo nativo não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
