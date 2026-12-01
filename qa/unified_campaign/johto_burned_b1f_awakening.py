"""Physical, bounded B1F awakening; original project callback, not HGSS choreography."""
import re
import struct
import subprocess
import sys
from copy import deepcopy
from qa.unified_campaign import johto_burned_b1f_landing as prev
from server.ruby_marshal import RubyData, loads

a, gold, REQUIRE = prev.a, prev.gold, prev.REQUIRE
SPEC, CONNECTION_COUNT, SOURCE_ROW = prev.SPEC, 0, None
regional_pbs, preserve_tables = prev.regional_pbs, prev.preserve_tables
RUBY="qa/unified_campaign/JohtoBurnedB1FAwakeningCheck.rb"
HARNESS="Data/blue-johto-burned-b1f-awakening.rb"
MODULE="JohtoBurnedB1FAwakeningCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_BURNED_TOWER_B1F_NATIVE_AWAKENING_ONCE_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=29
V28_BLOB="d7bf4082cefbeece88672fe68e224dd6bcf38849"
PRIOR={**prev.PRIOR,"native_b1f_arrival":{"run":46735825460,"job":142959286853,
       "commit":"c737d75053429bb161ff8f60c6020de67d02c1e1","harness_git_blob":V28_BLOB,"marker":prev.STATUS}}
PHASES=("BURNED_B1F_BEASTS_PHYSICAL_REFUSAL","BURNED_B1F_BEASTS_ORIGINAL_AWAKENING",
        "BURNED_B1F_BEASTS_NO_DUPLICATE","BURNED_B1F_BEASTS_NATIVE_RETURN")
TRIGGER=(20,17)
BEASTS=(("RAIKOU",14,14,"ef51f1ccf467a5f2175a37b242fdef075cce4c9d"),
        ("ENTEI",16,14,"c98293dc19139bf035618812402b19061fb3696d"),
        ("SUICUNE",15,16,"d15de53f1de0257a696885828ae0f512ca4e1db1"))
SCRIPT="BlueJohtoEcruteak.legendary_awakening"
HIDE='[3,4,5].each { |id| $game_self_switches[[$game_map.map_id,id,"A"]]=true }; $game_map.need_refresh=true'
LEGS=[1,1,1,1,1,4]
STEPS=sum(LEGS)
SCOPE={**{k:v for k,v in prev.SCOPE.items() if k not in {
       "seeded_only_prior_v27_silver_actual_win_after_negative","no_new_silver_battle_beasts_eusine_roaming_capture_or_morty"}},
       "bounded_clean_room_b1f_awakening_not_imported_full_floor":True,
       "synthetic_spawn_at_v28_native_waypoint_then_only_verified_silver_flag_seeded":True,
       "source_topology_references":{**prev.SCOPE["source_topology_references"],
          prev.old.PREV.ORIGIN+"files/fielddata/script/scr_seq/scr_seq_0024_D18R0102.s":
          "9c142b142fe63544249a9601d4b5e15c3bfaa42e"},
       "sprite_source_paths_and_git_blobs":{f"Graphics/Characters/Followers/{n}.png":b for n,_,_,b in BEASTS},
       "three_static_native_actor_pages_not_replayed_hgss_choreography":True,
       "static_qa_pose_and_observed_dialogue_not_native_modal_ui":True,
       "native_rival_battle_repeated":False,"roamers_capture_eusine_morty_or_other_rooms_validated":False}

def mount(game,stage,rows,serialize):
    payload,before,ids,widths=prev.mount(game,stage,rows,serialize)
    _,_,b=ids
    key=f"Data/Map{b:03d}.rxdata"
    m=loads(payload[key])
    old=deepcopy(m)
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    w,h=prev.DIM
    table=bytearray(m.attrs["@data"].data)
    # Exactly one playable tile from the HGSS two-tile trigger rectangle.
    patch={TRIGGER,*[(x,y) for y in range(14,17) for x in range(14,17)]}
    for x,y in patch:
        i=20+2*(x+w*y)
        REQUIRE(struct.unpack_from("<H",table,i)==(384,),"Solo original alterado.")
        struct.pack_into("<H",table,i,408)
    m.attrs["@data"]=RubyData("Table",bytes(table))
    def op(code,i,*args):
        return ruby("RPG::EventCommand",code=code,indent=i,parameters=list(args))
    def event(i,pos,pages,name):
        return ruby("RPG::Event",id=i,name=name.encode(),x=pos[0],y=pos[1],pages=pages)
    t=page(script=SCRIPT,touch=True)
    t.attrs["@list"]=[op(111,0,12,SCRIPT.encode()),op(355,1,HIDE.encode()),op(0,1),op(412,0),op(0,0)]
    m.attrs["@events"][2]=event(2,TRIGGER,[t],"JH_BURNED_QA_ORIGINAL_AWAKENING")
    for i,(n,x,y,_) in enumerate(BEASTS,3):
        live=page(script="nil",sprite=f"Followers/{n}")
        live.attrs["@list"]=[op(0,0)]
        live.attrs.update({"@direction_fix":True,"@walk_anime":False})
        empty=page(script="nil")
        empty.attrs["@list"]=[op(0,0)]
        empty.attrs["@condition"].attrs.update({"@self_switch_valid":True,"@self_switch_ch":b"A"})
        m.attrs["@events"][i]=event(i,(x,y),[live,empty],f"JH_BURNED_QA_{n}")
    REQUIRE(m.attrs["@events"][1]==old.attrs["@events"][1],"Retorno V28 mudou.")
    blank=deepcopy(m); blank.attrs["@events"]={}
    g=a.g
    ground=g.Ground(blank,loads(payload[a.o.TILES]))
    reach=g.walk(ground,prev.WAY)
    REQUIRE(reach=={TRIGGER:1,prev.WAY:0,(22,17):1,prev.LAND:2,prev.EXIT:3} and
            not g.allows(ground,(20,16),0) and not g.allows(ground,(23,15),0),
            "Corredor acessa saída ou recinto extra.")
    payload[key]=marshal(m,classes)
    REQUIRE(loads(payload[key])==m,"Porão não serializou.")
    system=loads(payload[a.o.SYSTEM])
    system.attrs.update(dict(zip(("@start_map_id","@start_x","@start_y"),(b,*prev.WAY),strict=True)))
    payload[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    return payload,before,ids,widths

def additional_files(game):
    result=prev.additional_files(game)
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==V28_BLOB,"Prova B1F V28 mudou.")
    for n,_,_,pinned in BEASTS:
        rel=f"Graphics/Characters/Followers/{n}.png"
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==pinned and
                a.ci.run_git(game,"hash-object","--no-filters",rel)==pinned,"Arte nativa de "+n+" mudou.")
        raw=a.o.read(game,rel,limit=64_000)
        REQUIRE(raw[:8]==b"\x89PNG\r\n\x1a\n" and raw[12:16]==b"IHDR" and
                struct.unpack_from(">IIBB",raw,16)==(256,256,8,6),"Sprite nativo com grade incorreta: "+n)
    return result  # All actors use exact stock sprites already present. Do not copy new assets.

def config(token,ids):
    return prev.config(token,ids).replace(b"JOHTO_BURNED_B1F_CONFIG_V1",b"JOHTO_BURNED_AWAKENING_CONFIG_V1",1)

def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo de despertar inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==10 and lines[:2]==["JOHTO_BURNED_AWAKENING_RESULT_V1",token] and
       all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),"Wire inválido.")
    _,t,b=ids
    expected=[[b,*prev.WAY],LEGS,[b,*TRIGGER,0,0,3],[b,*TRIGGER,1,1,0],
              [b,*TRIGGER,0,1,0],[b,*prev.EXIT,t,*prev.UP],[t,*prev.UP],[STEPS,STEPS,0]]
    REQUIRE([list(map(int,s.split(","))) for s in lines[2:]]==expected,"Guardas, sprites, passos ou retorno divergentes.")
    return {"native_player_touch_awaken_attempts":3,"native_event_acceptances":1,
        "original_dialogue_count":1,"beasts_awakened":True,"static_actors_hidden_after_awakening":True,
        "native_walk_steps":STEPS,"native_b1f_retreat_exact":True,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto Burned Tower despertar não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
