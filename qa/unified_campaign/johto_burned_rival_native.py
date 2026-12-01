"""All three source teams compiled. Only v0 played at the clean-room Silver actor."""
from copy import deepcopy
import re
import struct
import subprocess
import sys

from qa.unified_campaign import johto_ecruteak_burned_vestibule as old
from server.ruby_marshal import RubyData, loads

gold=old.gold
a=old.a
REQUIRE=a.REQUIRE
SPEC=old.SPEC
CONNECTION_COUNT=0
SOURCE_ROW=None
V26_BLOB="682e23ee1939f3ccc040fa0d8eb201bd859a7784"
TYPE="BLUE_JOHTO_BURNED_TOWER_RIVAL"
TYPE_PBS="PBS/trainer_types_johto_burned_rival_qa.txt"
TEAM_PBS="PBS/trainers_johto_burned_rival_qa.txt"
READY="Data/blue-johto-ecruteak-ready.txt"
READY_VALUE="BLUE_JOHTO_ECRUTEAK_V1_READY"
EXTRA_DATASETS=("trainer_types.dat","trainers.dat")
EXTRA_MARKERS=(READY.split("/")[-1],)
SPRITE="NPC_HGSS_Silver"
ACTOR_PNG="Graphics/Characters/"+SPRITE+".png"
ACTOR_BLOB="970924405be3ea9403b979c54be211e4a29745d1"
MOVES_BLOB="698261511dcc72b5403c39da2e9bea0d57d58ebc"
ART_TARGET=f"Graphics/Trainers/{TYPE}.png"
COMMON=(("GASTLY",20,("LICK","CONFUSERAY","MEANLOOK","CURSE")),
        ("MAGNEMITE",18,("THUNDERWAVE","THUNDERSHOCK","SUPERSONIC","SONICBOOM")),
        ("ZUBAT",20,("ASTONISH","SUPERSONIC","BITE","WINGATTACK")))
TEAMS=tuple(COMMON+(last,) for last in (
      ("QUILAVA",22,("FLAMEWHEEL","SMOKESCREEN","EMBER","QUICKATTACK")),
      ("CROCONAW",22,("SCARYFACE","ICEFANG","WATERGUN","BITE")),
      ("BAYLEEF",22,("SYNTHESIS","REFLECT","MAGICALLEAF","POISONPOWDER"))))
TEAM_INDEXES=(267,270,263)
ACTOR,STANCE=(23,14),(23,15)
OLD_HOME=old.INNER
DIMS=(27,28)
SCRIPT="BlueJohtoEcruteak.tower_rival"
LEGS=[16,19]
STEPS=sum(LEGS)
HARNESS="Data/blue-johto-burned-rival-native.rb"
RUBY="qa/unified_campaign/JohtoBurnedRivalNativeCheck.rb"
MODULE="JohtoBurnedRivalNativeCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_BURNED_RIVAL_NATIVE_V0_FOUR_KOS_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=27
PRIOR={"native_tower_intro":{"run":46726590363,"job":142926164483,"commit":"d833072a20cb3b6bfbf679cc1d76b2f67b3ab2f1",
                            "harness_git_blob":V26_BLOB,"marker":old.STATUS}}
PHASES=("BURNED_RIVAL_NATIVE_TYPE_COMPILE","BURNED_RIVAL_NATIVE_TEAMS_COMPILE","BURNED_RIVAL_TEAMS_CHECKED",
        "BURNED_RIVAL_PHYSICAL_STANCE","BURNED_RIVAL_PLAIN_REQUIRED","BURNED_RIVAL_STARTER_REQUIRED",
        "BURNED_RIVAL_NATIVE_V0_BATTLE","BURNED_RIVAL_NATIVE_START","BURNED_RIVAL_NATIVE_MOVES",
        "BURNED_RIVAL_NATIVE_OUTCOME","BURNED_RIVAL_NO_DUPLICATE","BURNED_RIVAL_NATIVE_EXIT")
SCOPE={**{k:v for k,v in old.SCOPE.items() if k not in {"rival_backend_probe_direct_not_physical_actor_or_battle",
                                                        "starts_from_verified_ecruteak_south_road"}},
       "source_topology_references":{**old.SCOPE["source_topology_references"],
         old.PREV.ORIGIN+"files/fielddata/script/scr_seq/scr_seq_0023_D18R0101.s":"434bd44598afa569d6593cfb99aac6c46f879dbf",
         old.PREV.ORIGIN+"include/constants/trainers.h":"f39b49953d36c7c2d85b92071c89a7b3802d2481",
         old.PREV.ORIGIN+"files/poketool/trainer/trainers.json":"f17aa25bfb0c04c7581cfaf3340858f7f465a369"},
       "three_hgss_starting_matchups":dict(zip(("CHIKORITA","CYNDAQUIL","TOTODILE"),TEAM_INDEXES,strict=True)),
       "only_native_battle_version_0_played":True,"clean_room_corridor_no_hgss_cutscene_or_b1f":True,
       "native_actor_source_blob":ACTOR_BLOB,"native_moves_source_blob":MOVES_BLOB,
       "qa_battle_portrait_actor_frame_only_not_original_front_png":True,
       "starts_from_v26_vestibule_waypoint_not_replaying_intro":True,
       "beasts_gym_or_badge_awarded":False}


def cells():
    w,h=DIMS
    def safe(x,y):
        return (12<=x<=18 and 22<=y<=26) or (18<=x<=23 and 22<=y<=24) or (x==23 and 14<=y<=21)
    surface=[(408+(x+y)%2) if safe(x,y) else 384 for y in range(h) for x in range(w)]
    out=surface+[0]*(2*w*h)
    return struct.pack("<5I",3,w,h,3,len(out))+struct.pack(f"<{len(out)}H",*out)


def mount(game,stage,rows,serialize):
    payload,before,ids,widths=old.mount(game,stage,rows,serialize)
    city,room=ids
    rel=f"Data/Map{room:03d}.rxdata"
    m=loads(payload[rel])
    original=deepcopy(m)
    m.attrs.update({"@width":DIMS[0],"@height":DIMS[1],"@data":RubyData("Table",cells())})
    # Pin the entire already-proven lower floor (not just the tiles walked).
    ow,oh=old.DIM
    old_values=struct.unpack_from(f"<{3*ow*oh}H",original.attrs["@data"].data,20)
    w,h=DIMS
    new_values=struct.unpack_from(f"<{3*w*h}H",m.attrs["@data"].data,20)
    REQUIRE(all(old_values[x+ow*(y+oh*z)]==new_values[x+w*(y+h*z)]
                for y in range(22,27) for x in range(12,19) for z in range(3)),"O piso já provado mudou.")
    empty=deepcopy(m); empty.attrs["@events"]={}
    g=a.g
    ground=g.Ground(empty,loads(payload[a.o.TILES]))
    REQUIRE([g.walk(ground,OLD_HOME,(old.INTRO,old.EXIT,ACTOR)).get(STANCE),
             g.walk(ground,STANCE,(old.INTRO,ACTOR)).get(old.EXIT)]==LEGS and
            not g.allows(ground,(22,16),0) and not g.allows(ground,(23,13),0),"Corredor ou escada não autorizada.")
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    actor=page(script=SCRIPT,sprite=SPRITE)
    actor.attrs.update({"@direction_fix":True,"@walk_anime":False})
    m.attrs["@events"][3]=ruby("RPG::Event",id=3,x=ACTOR[0],y=ACTOR[1],name=b"JH_BURNED_QA_SILVER",pages=[actor])
    REQUIRE(all(m.attrs["@events"][j]==original.attrs["@events"][j] for j in (1,2)),"Porta/intro anteriores mudaram.")
    payload[rel]=marshal(m,classes)
    REQUIRE(loads(payload[rel])==m,"Corredor não serializou.")
    system=loads(payload[a.o.SYSTEM])
    system.attrs.update(dict(zip(("@start_map_id","@start_x","@start_y"),(room,*OLD_HOME),strict=True)))
    payload[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    REQUIRE(loads(payload[a.o.SYSTEM])==system,"Spawn não é a prova anterior.")
    return payload,before,ids,widths


def pbs():
    out=[]
    for v,team in enumerate(TEAMS):
        out.append(f"[{TYPE},Rival,{v}]")
        for species,level,moves in team:
            out += [f"Pokemon = {species},{level}",f"    Moves = {','.join(moves)}"]
    return ("\n".join(out)+"\n").encode()


def portrait(raw):
    sys.path.insert(0,str(a.ci.ROOT/"scripts/regions"))
    try:
        from build_johto_elm_lab_v1 import decode_png,encode_png
    finally:
        sys.path.pop(0)
    _,h,rows=decode_png(raw,expected_width=256,max_height=256)
    REQUIRE(h==256 and all(len(row)==1024 for row in rows),"Frames de Silver incompatíveis.")
    frame=[row[:64*4] for row in rows[:64]]
    REQUIRE(any(a for row in frame for a in row[3::4]),"Frame de Silver vazio.")
    # Disposable visual only; not the game appearance or an imported trainer portrait.
    double=[b"".join(row[x:x+4]*2 for x in range(0,len(row),4)) for row in frame]
    return encode_png(128,[p for row in double for p in (row,row)])


def additional_files(game):
    out=old.additional_files(game)
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{old.RUBY}")==V26_BLOB,"Prova do vestíbulo mudou.")
    for path,blob in {ACTOR_PNG:ACTOR_BLOB,"Data/moves.dat":MOVES_BLOB}.items():
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{path}")==blob and
                a.ci.run_git(game,"hash-object","--no-filters",path)==blob,"Arte ou moves base divergem.")
    moves=loads(a.o.read(game,"Data/moves.dat",limit=500_000))
    REQUIRE({m for p in TEAMS for _,_,ls in p for m in ls} <= moves.keys() and "DRAGONCLAW" in moves,
            "Movimento fiel a HGSS não está disponível na base.")
    return {**out,ART_TARGET:portrait(a.o.read(game,ACTOR_PNG,limit=64_000)),TEAM_PBS:pbs(),
            TYPE_PBS:f"[{TYPE}]\nName = Rival\nGender = Male\nBaseMoney = 36\n".encode()}


def compile_stage():
    def render(p):
        species,level,moves=p
        return f"[:{species},{level},[{','.join(':'+x for x in moves)}]]"
    expected="["+",".join("["+",".join(map(render,t))+"]" for t in TEAMS)+"]"
    return f'''  target_types = "Data/trainer_types.dat"
  target_trainers = "Data/trainers.dat"
  old_types = load_data(target_types)
  old_trainers = load_data(target_trainers)
  raise "Invalid baseline trainer data" unless old_types.is_a?(Hash) && old_trainers.is_a?(Hash)
  GameData::Species.load
  GameData::Move.load
  GameData::Item.load
  GameData::Ability.load
  File.binwrite("{a.PHASE}","BURNED_RIVAL_NATIVE_TYPE_COMPILE")
  Compiler.send(:compile_trainer_types,"{TYPE_PBS}")
  local_types=load_data(target_types)
  raise "Unexpected trainer type or collision" unless local_types.keys==[:{TYPE}] &&
      (local_types.keys & old_types.keys).empty?
  save_data(old_types.merge(local_types),target_types)
  GameData::TrainerType.load
  File.binwrite("{a.PHASE}","BURNED_RIVAL_NATIVE_TEAMS_COMPILE")
  Compiler.send(:compile_trainers,"{TEAM_PBS}")
  trainers=load_data(target_trainers)
  expected={expected}
  keys=(0..2).map {{ |i| [:{TYPE},"Rival",i] }}
  raise "Rival key set includes unverified trainers" unless trainers.keys==keys && (trainers.keys & old_trainers.keys).empty?
  keys.each_with_index do |key,i|
    tr=trainers.fetch(key)
    raise "Invalid HGSS team/order/moves/items v#{{i}}" unless tr.version==i && tr.items.empty? &&
      tr.pokemon.map {{ |p| p.values_at(:species,:level,:moves) }}==expected[i] &&
      tr.pokemon.all? {{ |p| p[:item].nil? && p[:ability_index].nil? }}
  end
  save_data(old_trainers.merge(trainers),target_trainers)
  [[target_types,old_types,1],[target_trainers,old_trainers,3]].each do |file,previous,extra|
    compiled=load_data(file)
    raise "Unrelated native trainer data changed" unless compiled.length==previous.length+extra &&
      previous.all? {{ |key,val| Marshal.dump(val)==Marshal.dump(compiled.fetch(key)) }}
  end
  File.binwrite("{READY}","{READY_VALUE}")
  File.binwrite("{a.PHASE}","BURNED_RIVAL_TEAMS_CHECKED")
'''


regional_pbs=old.regional_pbs
preserve_tables=old.preserve_tables


def config(token,ids):
    REQUIRE(re.fullmatch(r"[0-9a-f]{24}",token),"Token inválido.")
    return ("JOHTO_BURNED_RIVAL_CONFIG_V1\n"+token+"\n"+",".join(map(str,ids))+"\n").encode()


def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo do rival inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==10 and ls[:2]==["JOHTO_BURNED_RIVAL_RESULT_V1",token] and
            all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),
            "Wire do rival inválido.")
    c,r=ids
    hp=[list(map(int,s.split(","))) for s in ls[2:]]
    REQUIRE(hp[:5]==[[r,*OLD_HOME],LEGS,[r,*STANCE],[0,1,2],[0,0,0,0,1,1,0,1]] and
            len(hp[5])==7 and hp[5][:6]==[1,1,0,0,0,0] and 4<=hp[5][6]<=10 and
            hp[6:]==[[r,*old.EXIT,c,*old.STREET],[STEPS,STEPS,1,0,0]],"Não provou quatro KOs nativos ou guardas.")
    return {"native_rosters_verified":TEAMS,"physical_native_battle_version":0,
            "native_rival_decision":1,"native_rival_team_final_hp":[0,0,0,0],
            "native_fight_started_once":True,"native_walk_steps":STEPS,
            "native_tower_returned_to_exact_city_sidewalk":True,"synthetic_autosaves":0,
            "beasts_awakened":False,"fog_awarded":False}


if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto regional rival da Burned Tower não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
