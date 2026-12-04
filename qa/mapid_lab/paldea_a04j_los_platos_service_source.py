"""Los Platos source reference, only quote synthetic costs/coverage."""
import json
import paldea_a04f_gate_services as frozen

SPEC="paldea_a04j_los_platos_service_source.json"
MARKER="MAPID_PALDEA_A04J_LOS_PLATOS_SERVICE_SOURCE_OK"
LOCKED=json.loads('''{"schema":"blue-mapid-paldea-a04j-los-platos-services-source-v1","scope":"no_callbacks_no_inventory_no_respawn","map":8001,"references":{"walkthrough":"https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Scarlet_and_Violet/Part_2#Pok%C3%A9mon_Center","store":"https://bulbapedia.bulbagarden.net/wiki/Los_Platos#Pok%C3%A9_Mart","machinery":"https://press.pokemon.com/pt-BR/NEW-POKEMON-PICNICS-AND-MORE-REVEALED-FOR-THE-POKEMON-SCARLET-AND-POKE","examples":"https://bulbapedia.bulbagarden.net/wiki/TM_Machine#List_of_TM_recipes"},"healing":{"position":[27,11,8],"currency":"none","party_target":"full_health","respawn_binding":null},"shop":{"position":[29,11,8],"currency_choices":["money","LP"],"source_unit_value_ratio":[1,1],"zero_badge_stock":{"POTION":200,"POKE_BALL":200,"ANTIDOTE":200,"BURN_HEAL":200,"ICE_HEAL":200,"AWAKENING":200,"PARALYZE_HEAL":200,"REVIVE":2000,"POKE_DOLL":300},"one_badge_examples":{"SUPER_POTION":700,"GREAT_BALL":600,"HEAL_BALL":300},"local_counter_required":true,"full_later_stock_mode":"not_imported"},"tm":{"position":[25,11,8],"currency":"LP","materials_required":true,"recipe_unlock_required":true,"recipes":{"005":{"move":"MUD_SLAP","LP":400,"material":"WOOPER_SLIME","amount":3},"012":{"move":"LOW_KICK","LP":400,"material":"MANKEY_FUR","amount":3},"019":{"move":"DISARMING_VOICE","LP":200,"material":"RALTS_DUST","amount":3}}},"tutorial_source":{"speaker":"Nemona","confirmed_original_points":5000,"materials":{"MANKEY_FUR":10,"RALTS_DUST":10,"WOOPER_SLIME":10},"recurrence_policy":"future_native_first_tutorial_only","current_claim_receipt":null},"blue_item_and_recipe_bindings":null,"active_callbacks":0}''')


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def validation(spec,a04f):
    need(spec==LOCKED,"unreviewed original prices, recipe or active callback")
    poses={row["role"]:row["player_pose"] for row in a04f["service"] if row["id"]==8001}
    need(poses=={"healing":spec["healing"]["position"],"poke_mart":spec["shop"]["position"],
                 "tm_machine":spec["tm"]["position"]} and a04f["configuration"]=="source_only_locked_before_scene",
         "wrong map service pose or activated gate contract")


def preview(spec,a04f,kind,position,pressed,**state):
    """Inert decision, not an interaction handler; no deduct, heal or grant."""
    validation(spec,a04f)
    names={"heal":"healing","shop":"shop","craft":"tm"}
    need(kind in names and type(pressed) is bool,"unknown counter or input")
    result=dict(marker=MARKER,source_allows=False,quote=None,heal_applied=False,payment_applied=False,
        item_added=False,tutorial_awarded=False,respawn_changed=False,gate_changed=False,save_written=False)
    service=spec[names[kind]]
    if position!=service["position"] or not pressed:
        return result
    if kind=="heal":
        need(set(state)=={"party_size"} and type(state["party_size"]) is int and 0<=state["party_size"]<=6,
             "unverified party state")
        if state["party_size"]>0:
            result.update(source_allows=True,quote={"cost":0,"target":"full_party_health"})
        return result
    if kind=="shop":
        need(set(state)=={"item","local_badges","currency","amount","balance"} and
              all(type(state[k]) is int for k in ("local_badges","amount","balance")) and
              0<=state["local_badges"]<=8 and state["amount"]>0 and state["balance"]>=0,
              "use verified Paldea gym badge count for a shop quote")
        visible=dict(service["zero_badge_stock"])
        if state["local_badges"]>=1:
            visible.update(service["one_badge_examples"])
        price=visible.get(state["item"])
        if not price or state["currency"] not in service["currency_choices"]:
            return result
        cost=price*state["amount"]
        result.update(source_allows=state["balance"]>=cost,quote={"currency":state["currency"],"cost":cost})
    else:
        need(set(state)=={"recipe","known","lp","materials"} and type(state["known"]) is bool and
             type(state["lp"]) is int and state["lp"]>=0 and isinstance(state["materials"],dict) and
             all(type(m) is int and m>=0 for m in state["materials"].values()),"invalid crafting quote")
        row=service["recipes"].get(state["recipe"])
        if not row or not state["known"]:
            return result
        ok=state["lp"]>=row["LP"] and state["materials"].get(row["material"],0)>=row["amount"]
        result.update(source_allows=ok,quote=dict(row))
    return result


def local_inputs():
    return [frozen.cabo.json_read(frozen.cabo.HERE/n) for n in (SPEC,frozen.SPEC)]
