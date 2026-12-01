"""V31: first native A-confirm at exact HGSS guide anchor, no puzzle claim."""
from copy import deepcopy
import re
import struct
import subprocess
import sys
from qa.unified_campaign import johto_ecruteak_gym_vestibule as prev
from server.ruby_marshal import RubyData, loads

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC,CONNECTION_COUNT,SOURCE_ROW=prev.SPEC,0,None
regional_pbs,preserve_tables=prev.regional_pbs,prev.preserve_tables
RUBY="qa/unified_campaign/JohtoEcruteakGymGuideCheck.rb"
HARNESS="Data/blue-johto-ecruteak-gym-guide.rb"
MODULE="JohtoEcruteakGymGuideCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_ECRUTEAK_GYM_NATIVE_GUIDE_CONFIRM_AND_RETURN_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=31
V30_BLOB="ac748e28a34f4dcab64e2e8b7b3c5844325710b6"
CORE_BLOB="18221158cbbc134bdb9a5110f2eb63396a462b20"
PRIOR={**prev.PRIOR,"native_gym_foyer":{"run":46743830411,"job":142987939750,
       "commit":"96feae1f9600f11d554d8f55fc4b357adb0ce0f0","harness_git_blob":V30_BLOB,"marker":prev.STATUS}}
PHASES=("ECRUTEAK_GYM_GUIDE_FOYER","ECRUTEAK_GYM_GUIDE_NATIVE_APPROACH",
        "ECRUTEAK_GYM_GUIDE_NATIVE_CONFIRM_AND_REPEAT","ECRUTEAK_GYM_GUIDE_NATIVE_RETURN")
GUIDE,STANCE=(18,51),(17,51)
SPRITE="NPC_LGPE_Gym_Guide"
ART="Graphics/Characters/"+SPRITE+".png"
ART_BLOB="fdfc07ecb78b23c3951808714bb6d4866bc00d78"
DIALOGUE="Os treinadores daqui usam Pokemon do tipo Fantasma. So a forca fisica nao basta."
SCRIPT='pbMessage(_INTL("'+DIALOGUE+'"))'
LEGS=[1,1,1,2]
SCOPE={"route34_started_on_previously_verified_apron":False,
    "source_topology_references":{**prev.SCOPE["source_topology_references"],
      prev.v26.PREV.ORIGIN+"files/msgdata/msg/msg_0614_T27GYM0101.json":"34fecb569f99e9edb32ee72b12ac1b1a68932139",
      prev.v26.PREV.ORIGIN+"src/field/gymmick/ecruteak.c":"5b16f24a3ae3c049393df41071cd15a72f81bf05",
      prev.v26.PREV.ORIGIN+"files/fielddata/mapmatrix/map_matrix/map_matrix_0090_T27GYM0101.bin":
          "dd26504c938b227763f32ecc2252e0d294f8e7b6"},
    "hgss_guide_xz":list(GUIDE),"native_body_stand_in_not_hgss_sunglasses":{ART:ART_BLOB},
    "localized_paraphrase_pre_fog_message":"msg_0614_T27GYM0101_00007",
    "emitted_message_observed_not_modal_rendering":True,
    "synthetic_spawn_from_actual_v30_bounded_checkpoint_and_v29_awakening":True,
    "only_two_clean_room_guide_tiles_added_no_map_data_imported":True,
    "candles_fog_effect_falls_trainers_morty_badge_surf_and_full_puzzle_untested":True}

def mount(game,stage,rows,serialize):
    payload,before,ids,widths=prev.mount(game,stage,rows,serialize)
    key=f"Data/Map{ids[2]:03d}.rxdata"
    m=loads(payload[key]); previous=deepcopy(m)
    w,h=prev.DIM
    data=bytearray(m.attrs["@data"].data)
    floor=struct.unpack_from("<H",data,20+2*(16+w*51))[0]
    wall=struct.unpack_from("<H",data,20+2*(17+w*51))[0]
    for x,y in (STANCE,GUIDE):
        i=20+2*(x+w*y)
        REQUIRE(struct.unpack_from("<H",data,i)==(wall,) and floor!=wall,"Acesso prévio mudou.")
        struct.pack_into("<H",data,i,floor)
    m.attrs["@data"]=RubyData("Table",bytes(data))
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    p=page(script=SCRIPT,sprite=SPRITE)
    p.attrs.update({"@walk_anime":False,"@direction_fix":True})
    p.attrs["@graphic"].attrs["@direction"]=4
    m.attrs["@events"][3]=ruby("RPG::Event",id=3,name=b"JH_ECR_GYM_QA_GUIDE",x=GUIDE[0],y=GUIDE[1],pages=[p])
    REQUIRE(all(m.attrs["@events"][i]==previous.attrs["@events"][i] for i in (1,2)),"Porta ou ejeção V30 mudou.")
    blank=deepcopy(m); blank.attrs["@events"]={}
    g=a.g; floor_grid=g.Ground(blank,loads(payload[a.o.TILES]))
    REQUIRE(g.walk(floor_grid,prev.POINT,(GUIDE,))=={prev.POINT:0,prev.GUARD_AT:1,prev.LAND:2,prev.EXIT:3,STANCE:2} and
        not g.allows(floor_grid,(16,49),0),"A proposta abriu percurso não apoiado.")
    payload[key]=marshal(m,classes)
    REQUIRE(loads(payload[key])==m,"Mapa não serializou.")
    system=loads(payload[a.o.SYSTEM])
    system.attrs.update(dict(zip(("@start_map_id","@start_x","@start_y"),(ids[2],*prev.POINT),strict=True)))
    payload[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    return payload,before,ids,widths

def additional_files(game):
    out=prev.additional_files(game)
    for rel,blob in ((prev.RUBY,V30_BLOB),("qa/unified_campaign/JohtoOpeningNativeCheck.rb",CORE_BLOB)):
        REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{rel}")==blob,"Prova V30.1 mudou.")
    REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{ART}")==ART_BLOB and
        a.ci.run_git(game,"hash-object","--no-filters",ART)==ART_BLOB and
        a.o.read(game,ART,limit=64_000).startswith(b"\x89PNG\r\n\x1a\n"),"Sprite substituto diverge.")
    return out

def config(token,ids):
    return prev.config(token,ids).replace(b"JOHTO_ECR_GYM_CONFIG_V1",b"JOHTO_ECR_GUIDE_CONFIG_V1",1)

def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo do guia inválido.")
    lines=raw.decode("ascii").splitlines()
    REQUIRE(len(lines)==9 and lines[:2]==["JOHTO_ECR_GUIDE_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in lines[2:]),"Wire inválido.")
    c,_,g=ids
    expect=[[g,*prev.POINT],LEGS,[g,*STANCE,0],[g,*STANCE,1],[g,*STANCE,2],
            [g,*prev.EXIT,c,*prev.STREET],[sum(LEGS),sum(LEGS),0]]
    REQUIRE([list(map(int,s.split(","))) for s in lines[2:]]==expect,"Não provou A, repetição ou retorno.")
    return {"native_guide_confirmations":2,"native_guide_dialogues":2,"native_wrong_facing_rejected":True,
        "native_walk_steps":sum(LEGS),"native_ordinary_exit":True,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto guia de Ecruteak não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
