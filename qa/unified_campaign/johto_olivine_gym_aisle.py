"""Olivine: source-constrained clean-room aisle to genuine Jasmine first action."""
from copy import deepcopy
import re,struct,subprocess,sys
from qa.unified_campaign import johto_olivine_gym_entry as prev
from server.ruby_marshal import RubyData,loads,text

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC,CONNECTION_COUNT,SOURCE_ROW=prev.SPEC,0,None
RUBY="qa/unified_campaign/JohtoOlivineGymAisleCheck.rb"
HARNESS="Data/blue-johto-olivine-gym-aisle.rb"
MODULE="JohtoOlivineGymAisleCheck"
SCHEMA=70
STATUS="WINDOWS_REGIONAL_JOHTO_OLIVINE_NATIVE_GATED_JASMINE_AISLE_AND_PRE_BATTLE_GUARD_PASSED_NOT_RELEASE_APPROVED"
PHASES=("OLIVINE_JASMINE_NATIVE_BOTH_PREREQUISITES_ENTRY","OLIVINE_JASMINE_NATIVE_CENTRAL_AISLE",
        "OLIVINE_JASMINE_NATIVE_ACTION_BACKEND_REFUSAL","OLIVINE_JASMINE_NATIVE_RETURN")
ROOM="Olivine Gym Central Aisle Clean-Room QA"
ACTOR,STAND=(6,5),(6,6)
ROW1,ROW2=(6,23),(6,15)
HOME=prev.PORCH
LEGS=[1,3,8,9,21]
PORT=MODULE+".native_gate"
CALL=MODULE+".native_jasmine"
SPRITE="NPC_HGSS_Jasmine"
ART=f"Graphics/Characters/{SPRITE}.png"
ART_BLOB="0f5f0258759aa57887107c7cc5babb84681a6d57"
FRONT="Graphics/Trainers/JOHTOIAN_HGSS_JASMINE.png"
FRONT_BLOB="40d180503c5a46a61709026a2ff4cd801072c6ff"
PRIOR={**prev.PRIOR,"actual_v69_native_first_entry_and_reentry":{
        "run":46849633145,"job":143350701033,"commit":"0559dc2fe1a8a3983b90c6cf2a01ba9e14b1faa4",
        "harness_git_blob":"2c0ef8505d95e72fe086f1eb741a1ed5ab069a37","marker":prev.STATUS}}
SCOPE={"route34_started_on_previously_verified_apron":False,
       "start_on_exact_v69_outside_porch":HOME,"native_first_gym_entry_from_two_actual_prerequisite_receipts":True,
       "only_qa_entry_binding_retargeted_native_command_sequence_retained":True,
       "full_olivine_gym_or_scripted_cinematics_not_installed":True,
       "hgss_source_layout_references":{**prev.SCOPE["source_coordinates_only_not_full_hgss_room"],
          "first_two_scene_rows_crossed_physically_but_event_sequences_unmounted":[ROW1[1],ROW2[1]],"actor":ACTOR},
       "new_center_aisle_clean_room_stock_three_cells_wide":True,
       "jasmine_actor_stock_native_art":ART_BLOB,
       "battle_reference_only_not_loaded":{
          "index":33,"trainer_constants":"f39b49953d36c7c2d85b92071c89a7b3802d2481",
          "hgss_roster":"f17aa25bfb0c04c7581cfaf3340858f7f465a369","future_portrait":FRONT_BLOB},
       "original_jasmine_challenge_called_twice_backend_refused_no_battle":True,
       "no_native_mineral_or_shipped_content":True}

def mount(game,stage,rows,serialize):
    data,before,ids,widths=prev.mount(game,stage,rows,serialize)
    c,r=ids; city,room=(f"Data/Map{i:03d}.rxdata" for i in ids)
    outside=loads(data[city]); inside=loads(data[room])
    gate=outside.attrs["@events"][1].attrs["@pages"][0].attrs["@list"][0].attrs
    REQUIRE(gate["@code"]==111 and gate["@parameters"]==[12,prev.CALL.encode()],"Guarda V69 mudou.")
    gate["@parameters"]=[12,PORT.encode()]
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    w,h=prev.DIM; original=inside.attrs["@data"].data; update=bytearray(original)
    off=lambda x,y,z:20+2*(x+w*(y+h*z))
    added={(x,y,0) for y in range(5,24) for x in range(5,8)}
    for x,y,z in added:
        REQUIRE(struct.unpack_from("<H",original,off(x,y,z))==(1904,),"Piso novo sairia da antiga parede.")
        struct.pack_into("<H",update,off(x,y,z),1092+(x+y)%2)
    REQUIRE(struct.unpack_from("<H",original,off(*ROW1,2))==(2297,),"Barreira anterior mudou.")
    struct.pack_into("<H",update,off(*ROW1,2),0)
    blank=deepcopy(inside);blank.attrs.update({"@events":{},"@data":RubyData("Table",bytes(update))})
    g=a.g; floor=g.Ground(blank,loads(data[a.o.TILES]))
    blocked=(prev.EXIT,ACTOR)
    REQUIRE(len(g.walk(floor,prev.LAND))==77 and
        [g.walk(floor,p,blocked if q!=prev.EXIT else (ACTOR,)).get(q) for p,q in
         ((prev.LAND,ROW1),(ROW1,ROW2),(ROW2,STAND),(STAND,prev.EXIT))]==LEGS[1:] and
        all(not g.allows(floor,p,0) for p in ((6,4),(4,15),(8,15),(4,23),(8,23))),
        "Corredor abriu superfície fora da ala única.")
    inside.attrs["@data"]=blank.attrs["@data"]
    REQUIRE(set(inside.attrs["@events"])=={1},"A sala de V69 deixou de ser vazia.")
    inside.attrs["@events"][2]=ruby("RPG::Event",id=2,name=b"JH_OLIVINE_JASMINE_QA",x=ACTOR[0],y=ACTOR[1],
                                    pages=[page(script=CALL,sprite=SPRITE)])
    for rel,m in ((city,outside),(room,inside)):
        data[rel]=marshal(m,classes)
        REQUIRE(loads(data[rel])==m,"Mapa não serializou.")
    maps=loads(data[a.o.INFOS])
    REQUIRE(maps[r].attrs["@name"]==prev.ROOM.encode(),"Nome do vestíbulo mudou.")
    maps[r].attrs["@name"]=ROOM.encode()
    data[a.o.INFOS]=serialize(maps)
    system=loads(data[a.o.SYSTEM])
    system.attrs.update({"@start_map_id":c,"@start_x":HOME[0],"@start_y":HOME[1]})
    data[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(data[a.o.INFOS])==maps and loads(data[a.o.SYSTEM])==system,"Índice/spawn mudou.")
    return data,before,ids,widths

def additional_files(game):
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==
            PRIOR["actual_v69_native_first_entry_and_reentry"]["harness_git_blob"],"Recibo nativo V69 mudou.")
    for rel,pin,dim in ((ART,ART_BLOB,(256,256)),(FRONT,FRONT_BLOB,(160,160))):
        raw=a.o.read(game,rel,limit=64000)
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==pin and
                a.ci.run_git(game,"hash-object","--no-filters",rel)==pin and
                raw.startswith(b"\x89PNG\r\n\x1a\n") and struct.unpack_from(">II",raw,16)==dim,
                "Sprite ou retrato stock Jasmine mudou.")
    REQUIRE(a.o.read(game,"Data/blue-johto-jasmine-ready.txt",optional=True) is None,
            "Backend de batalha não era permitido.")
    return prev.additional_files(game)

def regional_pbs(ids):
    data=prev.regional_pbs(ids)
    data[a.LOCAL_PBS_METADATA]=data[a.LOCAL_PBS_METADATA].replace(prev.ROOM.encode(),ROOM.encode())
    return data

def preserve_tables(old,new,om,nm,ids):
    REQUIRE(text(nm[ids[1]].attrs["@real_name"])==ROOM,"Metadados do corredor mudaram.")
    normalized=deepcopy(nm)
    normalized[ids[1]].attrs["@real_name"]=prev.ROOM.encode()
    return prev.preserve_tables(old,new,om,normalized,ids)

def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return f"JOHTO_OLIVINE_JASMINE_AISLE_CONFIG_V1\n{token}\n{ids[0]},{ids[1]}\n".encode()

def proof(raw,token,ids):
    REQUIRE(len(raw)<1400 and raw.endswith(b"\n"),"Recibo inválido.")
    ls=raw.decode("ascii").splitlines(); c,r=ids
    REQUIRE(len(ls)==12 and ls[:2]==["JOHTO_OLIVINE_JASMINE_AISLE_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    expect=[[c,*HOME],LEGS,[c,*prev.DOOR,r,*prev.LAND],[r,*ROW1,r,*ROW2],[r,*STAND,8,*ACTOR],
            [1,0,0],[1,1,1,0,0,3],[r,*prev.EXIT,c,*HOME],[c,*HOME],[42,42,0,0,0]]
    REQUIRE([list(map(int,row.split(","))) for row in ls[2:]]==expect,"Passagem nativa, Jasmine ou retorno divergiram.")
    return {"native_entrances":1,"actual_prerequisites_cure_and_storm":True,"native_steps":42,
            "stock_jasmine_actor_source_coordinates":ACTOR,"authored_jasmine_backend_refusals":2,
            "no_battle_no_mineral_no_cinematic":True,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto corredor de Jasmine não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
