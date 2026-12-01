"""Rocket Grunt 0 and guard for Grunt 1, no installed/publication state."""
from copy import copy
import re
from qa.unified_campaign import johto_native_overlay as o
from qa.unified_campaign import johto_route32_south_audit as geo
from qa.unified_campaign import johto_well_story_gate as story
from qa.unified_campaign import johto_slowpoke_well_trial as well
from server.ruby_marshal import loads

REQUIRE=o.REQUIRE
TRAINER_TYPE="BLUE_JOHTO_ROCKET_GRUNT"
ROSTERS=([("RATTATA",9),("RATTATA",9)],
         [("RATTATA",7),("ZUBAT",9),("ZUBAT",9)])
TRAINERS="PBS/trainers_johto_rocket_qa.txt"
TYPES="PBS/trainer_types_johto_rocket_qa.txt"
COMPILED_TRAINERS="trainers.dat"
COMPILED_TYPES="trainer_types.dat"
PROBE="Data/blue-johto-well-rocket.rb"
READY="Data/blue-johto-azalea-ready.txt"
READY_VALUE="BLUE_JOHTO_AZALEA_V1_READY"
BATTLE_ART="Graphics/Trainers/TEAMROCKET_M.png"
QA_BATTLE_ART=f"Graphics/Trainers/{TRAINER_TYPE}.png"
FIELD_ART="Graphics/Characters/trainer_TEAMROCKET_M.png"
ART={BATTLE_ART:"a2f69e9dca516e000a7e0c72913ff6a0015ad6a0",
     FIELD_ART:"99f19977433777adb16aa4b124c540a27d8150df"}
POS=((35,28),(34,18))
STANCES=((34,28),(34,19))
FACING=(6,8)
PBS_TYPE="PBS/trainer_types.txt"
PBS_TYPE_BLOB="0e75d392fffef2ed73fba5e256f42d0dd1c13d03"
HGSS={
    "https://github.com/pret/pokeheartgold/blob/1bb969ba758933a0bc319bbf4017ea0a2ffda588/files/poketool/trainer/trainers.json":"f17aa25bfb0c04c7581cfaf3340858f7f465a369",
    well.ZONE_URL+"170_D26R0102.json":well.ZONE_BLOBS["170_D26R0102.json"],
}


def stage_rockets(payload,ids,tools):
    _,_,_,floor=ids
    classes,page,_,ruby,marshal,_=tools
    p=f"Data/Map{floor:03d}.rxdata"
    m=loads(payload[p]); previous=dict(m.attrs)
    geom=copy(m); geom.attrs={**m.attrs,"@events":{}}
    grid=geo.Ground(geom,loads(payload[o.TILES]))
    blocked=(*POS,well.B1F_MOUTH)
    REQUIRE(tuple(m.attrs["@events"])==(1,) and all(geo.allows(grid,q,0) for q in (*POS,*STANCES)) and
            tuple(geo.walk(grid,well.B1F_APRON,blocked).get(q) for q in STANCES)==(2,11) and
            tuple(geo.tile_stack(grid,q) for q in (*POS,*STANCES))==((385,),(384,),(384,),(392,)),
            "Trilha seca ou posição proposta dos Rockets mudou.")
    for version,(x,y) in enumerate(POS):
        handler=f"BlueJohtoAzalea.rocket_grunt({version})"
        actor=page(script=handler,sprite="trainer_TEAMROCKET_M")
        m.attrs["@events"][2+version]=ruby("RPG::Event",id=2+version,name=f"JH_WELL_ROCKET_QA_{version}".encode(),
                                          x=x,y=y,pages=[actor])
    blob=marshal(m,classes)
    REQUIRE(loads(blob)==m and all(m.attrs[k]==v for k,v in previous.items() if k!="@events"),
            "Eventos alteraram a geometria original do Poço.")
    return {p:blob}


def exact_native_sources(game,git,revision):
    for rel,sha in {**ART,PBS_TYPE:PBS_TYPE_BLOB}.items():
        REQUIRE(git(game,"rev-parse",f"{revision}:{rel}")==sha,"Blob da base Rocket mudou: "+rel)
        if rel in ART:
            REQUIRE(git(game,"hash-object","--no-filters",rel)==sha and
                    o.read(game,rel,limit=128_000).startswith(b"\x89PNG\r\n\x1a\n"),
                    "Arte da base Rocket ausente ou alterada.")
    raw=o.read(game,PBS_TYPE,limit=2_000_000).decode("utf-8-sig")
    row=re.findall(r"^\[TEAMROCKET_M\][ \t]*\n((?:[A-Za-z].*\n)+)", raw.replace("\r\n","\n"),re.M)
    REQUIRE(row==["Name = Team Rocket\nGender = Male\nBaseMoney = 32\n"],
            "PBS da classe nativa Rocket diverge.")
    return f"[{TRAINER_TYPE}]\n{row[0]}".encode("ascii")


def trainers_pbs():
    lines=[]
    for n,team in enumerate(ROSTERS):
        lines += [f"[{TRAINER_TYPE},Rocket,{n}]"]
        for species,lv in team:
            lines += [f"Pokemon = {species},{lv}"]
            if species=="RATTATA": lines += ["    AbilityIndex = 1"]
        lines += [""]
    return "\n".join(lines).encode("ascii")



def compile_native_into_existing():
    return f'''  original_types = load_data("Data/{COMPILED_TYPES}")
  original_trainers = load_data("Data/{COMPILED_TRAINERS}")
  GameData::Species.load
  GameData::Item.load
  GameData::Move.load
  GameData::Ability.load
  File.binwrite("Data/blue-johto-azalea-phase.txt", "ROCKET_TYPES_COMPILING")
  Compiler.send(:compile_trainer_types, "{TYPES}")
  rocket_types = load_data("Data/{COMPILED_TYPES}")
  raise "Rocket type compiled wrong or overlaps baseline" unless original_types.is_a?(Hash) &&
    rocket_types.keys == [:{TRAINER_TYPE}] && (rocket_types.keys & original_types.keys).empty?
  old_kind=original_types.fetch(:TEAMROCKET_M)
  new_kind=rocket_types.fetch(:{TRAINER_TYPE})
  raise "Rocket trainer type differs from pinned native class" unless
    [new_kind.real_name,new_kind.gender,new_kind.base_money]==[old_kind.real_name,old_kind.gender,old_kind.base_money]
  save_data(original_types.merge(rocket_types), "Data/{COMPILED_TYPES}")
  GameData::TrainerType.load
  File.binwrite("Data/blue-johto-azalea-phase.txt", "ROCKET_TEAMS_COMPILING")
  Compiler.send(:compile_trainers, "{TRAINERS}")
  rocket_trainers = load_data("Data/{COMPILED_TRAINERS}")
  raise "Rocket trainer batch overlaps baseline" unless original_trainers.is_a?(Hash) &&
    rocket_trainers.length==2 && (rocket_trainers.keys & original_trainers.keys).empty?
  exact = {{0=>[[:RATTATA,9,1],[:RATTATA,9,1]],1=>[[:RATTATA,7,1],[:ZUBAT,9,nil],[:ZUBAT,9,nil]]}}
  rocket_trainers.each_value do |entry|
    raise "Wrong native Rocket trainer or roster" unless entry.real_name=="Rocket" &&
      entry.trainer_type==:{TRAINER_TYPE} && entry.pokemon.map {{ |pk| pk.values_at(:species,:level,:ability_index) }}==exact.delete(entry.version)
  end
  raise "Missing native Rocket version" unless exact.empty?
  save_data(original_trainers.merge(rocket_trainers),"Data/{COMPILED_TRAINERS}")
  [[original_types,"{COMPILED_TYPES}",1],[original_trainers,"{COMPILED_TRAINERS}",2]].each do |old,file,extra|
    readback=load_data("Data/"+file)
    raise "Unrelated native trainer data changed" unless readback.length==old.length+extra &&
      old.all? {{ |key,value| Marshal.dump(value)==Marshal.dump(readback.fetch(key)) }}
  end
  File.binwrite("Data/blue-johto-azalea-phase.txt", "ROCKET_TEAMS_READY")
'''
