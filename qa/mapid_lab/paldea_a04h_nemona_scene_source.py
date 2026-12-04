"""Validate original Nemona #2 data. Nothing calls the battle engine or writes game state."""
import paldea_a04f_gate_services as gate
import paldea_cabo_poco as cabo

MARKER="MAPID_PALDEA_A04H_NEMONA_SECOND_BATTLE_SOURCE_SCOPE_OK"
SPEC="paldea_a04h_nemona_scene_source.json"
SOURCES={"scene":"https://bulbapedia.bulbagarden.net/wiki/Walkthrough:Pok%C3%A9mon_Scarlet_and_Violet/Part_2#The_Price_of_Admission","branch":"https://bulbapedia.bulbagarden.net/wiki/Nemona#Second_battle","crosscheck":"https://www.serebii.net/pokearth/paldea/southprovinceareaone.shtml","official":"https://press.pokemon.com/pt-BR/NEW-DETAILS-REVEALED-FOR-POKEMON-SCARLET-AND-POKEMON-VIOLET-INCLUDING-"}
STARTS={
    "SPRIGATITO": ("QUAXLY","TORRENT",["POUND","GROWL","WATERGUN","WORKUP"]),
    "FUECOCO": ("SPRIGATITO","OVERGROW",["SCRATCH","TAILWHIP","LEAFAGE","BITE"]),
    "QUAXLY": ("FUECOCO","BLAZE",["TACKLE","LEER","EMBER","ROUND"]),
}
FIRST=dict(level=8,gender="male",item=None,tera=None)
PAWMI=dict(species="PAWMI",level=9,gender="male",item=None,ability="STATIC",
           moves=["THUNDERSHOCK"],tera="ELECTRIC",tera_at="first_opportunity_if_sent")
PROGRESSION=dict(win="native_story_continues_after_encounter",
                 loss="native_story_continues_without_blackout",
                 other="no_inference_or_open_gate",
                 late_revisit="require_own_native_evidence_no_replay",live_receipt=None)
INERT=dict(active_scene=False,active_battle=False,door_unlocked=False,
           inventory_changed=False,save_written=False)


def inspect(spec,south):
    cabo.need(set(spec)=={"schema","scope","sources","actor","position","battle","progression"} and
         spec["schema"]=="blue-mapid-paldea-a04h-nemona-gate-source-v1" and
         spec["scope"]=="source_only_no_scene_or_travel" and spec["sources"]==SOURCES,
         "unreviewed scene source, scope or shape")
    actor=dict(canonical="Nemona",source_map=8012,appearance="catches_up_to_player_at_city_gate",
               overworld_sprite=None,battle_sprite=None,placed=False)
    cabo.need(spec["actor"]==actor,"a different actor, mock sprite or active position was supplied")
    arm=south["gate"]
    exterior=arm["exterior"]
    cabo.need(south["configuration"]=="source_only_locked_before_scene" and
         arm["commissioned_doors"]==0 and arm["quest_gate_receipt"] is None and
         spec["position"]==dict(gate_approach=exterior["approach"],cap=exterior["cap"],encounter_tile=None) and
         tuple(exterior["approach"])==gate.BOUNDARY["exterior"][2] and
         tuple(exterior["cap"])==gate.BOUNDARY["exterior"][3],"freeze exact gate, not a fabricated battle trigger")
    starters={k:dict(species=v[0],ability=v[1],moves=v[2]) for k,v in STARTS.items()}
    battle=dict(number=2,player_tera=False,starter_selection="stored_initial_partner_choice",
        first_opponents=starters,first_common=FIRST,second=PAWMI,reward_win=dict(money=540,revives_after_scene=3),
        reward_loss=None)
    cabo.need(spec["battle"]==battle,"original battle roster, ability, Tera or rewards changed")
    cabo.need(spec["progression"]==PROGRESSION,"do not turn defeat into blackout or add active progression")
    return battle


def preview_result(spec,south,starter,observation):
    """Pure expected observation, not a production flag or unlocked door."""
    b=inspect(spec,south)
    cabo.need(starter in STARTS,"no source match for the stored starter")
    cabo.need(observation in {"not_started","in_battle","win","loss","interrupted","unknown","revisit"},
              "unreviewed result")
    initial={**b["first_common"],**b["first_opponents"][starter]}
    pawmi={**b["second"],"moves":list(b["second"]["moves"])}
    evidence=observation in ("win","loss")
    return dict(marker=MARKER,original_case=observation,party=[initial,pawmi],
                source_story_can_continue=evidence,source_blackout=False if evidence else None,
                source_win_rewards=b["reward_win"] if observation=="win" else None,**INERT)


def local_inputs():
    return [cabo.json_read(cabo.HERE/n) for n in (SPEC,gate.SPEC)]
