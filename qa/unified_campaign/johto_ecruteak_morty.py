"""V36: native sourced Morty and original regional reward after local candle gate."""
from copy import deepcopy
import re
import struct
import subprocess
import sys
from qa.unified_campaign import johto_ecruteak_martha as prev
from server.ruby_marshal import RubyData, loads

a,gold,REQUIRE=prev.a,prev.gold,prev.REQUIRE
SPEC,CONNECTION_COUNT,SOURCE_ROW=prev.SPEC,0,None
regional_pbs,preserve_tables=prev.regional_pbs,prev.preserve_tables
vest=prev.prev.prev.prev.prev.prev
RUBY="qa/unified_campaign/JohtoEcruteakMortyCheck.rb"
CONTROLS="qa/unified_campaign/JohtoEcruteakMortyBattleInput.rb"
HARNESS="Data/blue-johto-ecruteak-morty.rb"
DRIVER="Data/blue-johto-ecruteak-morty-battle-input.rb"
HELPER="Data/blue-johto-ecruteak-previous-martha.rb"
MODULE="JohtoEcruteakMortyCheck"
STATUS="WINDOWS_REGIONAL_JOHTO_ECRUTEAK_NATIVE_MORTY_FOUR_KOS_AND_REGIONAL_FOG_PASSED_NOT_RELEASE_APPROVED"
SCHEMA=36
V35_BLOB="703d60186f4c14138caae0e074c2c84ea2a940eb"
PRIOR={**prev.PRIOR,"native_fourth_candle":{"run":46762320102,"job":143053851205,
    "commit":"159cb67796044fe88d67b0e00823c6b5bd4a7521","harness_git_blob":V35_BLOB,"marker":prev.STATUS}}
PBS="PBS/trainers_johto_ecruteak_morty_qa.txt"
MARK="Data/blue-johto-ecruteak-ready.txt"
TYPE="BLUE_JOHTO_MORTY"
SOURCE_TYPE="JOHTOIAN_HGSS_MORTY"
ACTOR_ART="Graphics/Characters/NPC_HGSS_Morty.png"
FRONT_ART=f"Graphics/Trainers/{SOURCE_TYPE}.png"
FRONT_ALIAS=f"Graphics/Trainers/{TYPE}.png"
PINS={ACTOR_ART:"6efd4e1e7965f5ee6fb5333455dc1d8ec3ed0c67",
      FRONT_ART:"1bb28fb3335c68d83a5cffbc2d3bccdf2652baa2",
      "Data/moves.dat":"698261511dcc72b5403c39da2e9bea0d57d58ebc",
      "Data/items.dat":"a95f40c9ae7e7b6616d2b2de181946a4f46fa42c"}
EXTRA_DATASETS=("trainer_types.dat","trainers.dat")
EXTRA_MARKERS=prev.EXTRA_MARKERS+(MARK.split("/")[-1],)
ACTOR,STANCE=(10,8),(10,9)
CALL=MODULE+".challenge"
TEAM=(("GASTLY",21,None,("LICK","SPITE","MEANLOOK","CURSE")),
      ("HAUNTER",21,None,("HYPNOSIS","DREAMEATER","CURSE","NIGHTMARE")),
      ("GENGAR",25,"SITRUSBERRY",("HYPNOSIS","SHADOWBALL","MEANLOOK","SUCKERPUNCH")),
      ("HAUNTER",23,None,("CURSE","MEANLOOK","SUCKERPUNCH","NIGHTSHADE")))
ITEMS=("HYPERPOTION","HYPERPOTION")
LEGS=[16,49,1,2]
PHASES=("ECRUTEAK_MARTHA_COMPILE_FOUR_REVIEWED_TEAMS","ECRUTEAK_MORTY_COMPILE_ORIGINAL_ROSTER",
        "ECRUTEAK_MORTY_NATIVE_APPROACH","ECRUTEAK_MORTY_REFUSES_WITHOUT_CANDLES",
        "ECRUTEAK_MORTY_REFUSES_WITH_THREE_CANDLES","ECRUTEAK_MORTY_NATIVE_BATTLE",
        "ECRUTEAK_MORTY_NATIVE_MOVES","ECRUTEAK_MORTY_NATIVE_OUTCOME","ECRUTEAK_MORTY_FOG_ONCE_AND_RETURN")
SCOPE={"route34_started_on_previously_verified_apron":False,
    "source_topology_references":prev.SCOPE["source_topology_references"],
    "hgss_morty_trainer_key":31,"hgss_morty_actor_xz":list(ACTOR),
    "starts_from_v35_proven_stance_new_isolated_profile":True,
    "prior_candles_seeded_only_from_verified_runs_after_physical_refusals":True,
    "four_candle_access_is_local_fixture_order_not_claim_hgss_grid":True,
    "native_original_project_morty_callback_awards_only_johto_fog":True,
    "no_tm30_hm_surf_usage_fog_renderer_full_puzzle_rematch_or_publication":True,
    "authentic_roster_items_moves_but_not_original_ai_or_award_amount":True,
    "native_stock_asset_hashes":PINS}

def mount(game,stage,rows,serialize):
    payload,before,ids,widths=prev.mount(game,stage,rows,serialize)
    rid=ids[2]; key=f"Data/Map{rid:03d}.rxdata"; m=loads(payload[key])
    w,h=vest.DIM
    data=bytearray(m.attrs["@data"].data)
    at=lambda x,y:20+2*(x+w*y)
    floor=struct.unpack_from("<H",data,at(11,21))[0]
    wall=struct.unpack_from("<H",data,at(10,20))[0]
    for x,y in [*((9,y) for y in range(9,22)),(10,21),STANCE,ACTOR]:
        REQUIRE(struct.unpack_from("<H",data,at(x,y))==(wall,) and floor!=wall,"Recorte anterior mudou.")
        struct.pack_into("<H",data,at(x,y),floor)
    m.attrs["@data"]=RubyData("Table",bytes(data))
    original=deepcopy(m.attrs["@events"])
    classes,page,_,ruby,marshal,_=a.opening.gate.tools(a.ci.ROOT)
    pg=page(script=CALL,sprite="NPC_HGSS_Morty")
    pg.attrs.update({"@direction_fix":True,"@walk_anime":False})
    m.attrs["@events"][8]=ruby("RPG::Event",id=8,name=b"JH_ECR_MORTY_QA",x=10,y=8,pages=[pg])
    REQUIRE(all(m.attrs["@events"][k]==v for k,v in original.items()),"Vela anterior ou guia mudou.")
    blank=deepcopy(m); blank.attrs["@events"]={}
    g=a.g; grid=g.Ground(blank,loads(payload[a.o.TILES]))
    blocked=tuple((e.attrs["@x"],e.attrs["@y"]) for k,e in original.items() if k>=3)+(ACTOR,)
    reach=g.walk(grid,prev.STANCE,blocked)
    REQUIRE(reach.get(STANCE)==LEGS[0] and len(reach)==61 and
        g.walk(grid,STANCE,blocked).get(vest.POINT)==LEGS[1] and
        all(not g.allows(grid,p,0) for p in ((10,20),(12,20),(10,10),(11,9))),
        "Caminho proposto perdeu recorte ou abriu ala indevida.")
    payload[key]=marshal(m,classes)
    REQUIRE(loads(payload[key])==m,"Mapa não serializou.")
    system=loads(payload[a.o.SYSTEM])
    system.attrs.update(dict(zip(("@start_map_id","@start_x","@start_y"),(rid,*prev.STANCE),strict=True)))
    payload[a.o.SYSTEM]=serialize(system,a.o.NATIVE_SYSTEM_CLASSES)
    return payload,before,ids,widths

def roster_pbs():
    text=[f"[{TYPE},Morty,0]","Items = "+",".join(ITEMS)]
    for species,level,item,moves in TEAM:
        text += [f"Pokemon = {species},{level}","    Moves = "+",".join(moves)]
        if item:
            text += ["    Item = "+item]
    return ("\n".join(text)+"\n").encode()

def additional_files(game):
    out=prev.additional_files(game)
    REQUIRE(a.ci.run_git(a.ci.ROOT,"rev-parse",f"HEAD:{prev.RUBY}")==V35_BLOB,"Recibo V35 mudou.")
    raw=subprocess.run(["git","cat-file","blob",V35_BLOB],cwd=a.ci.ROOT,capture_output=True,check=True,timeout=10).stdout
    REQUIRE(0<len(raw)<12000 and b"def self.challenge" in raw,"Callback anterior indisponível.")
    for rel,digest in PINS.items():
        REQUIRE(a.ci.run_git(game,"rev-parse",f"{a.preview.BASE_REV}:{rel}")==digest and
                a.ci.run_git(game,"hash-object","--no-filters",rel)==digest,"Dados ou arte Morty divergem.")
    req_moves={m for _,_,_,ms in TEAM for m in ms}|{"DRAGONCLAW"}
    REQUIRE(req_moves <= loads(a.o.read(game,"Data/moves.dat",limit=500_000)).keys() and
         {"HYPERPOTION","SITRUSBERRY"} <= loads(a.o.read(game,"Data/items.dat",limit=500_000)).keys(),
         "Items/moves exatos indisponíveis; não substituir.")
    front=a.o.read(game,FRONT_ART,limit=64_000)
    REQUIRE(front.startswith(b"\x89PNG\r\n\x1a\n") and struct.unpack_from(">II",front,16)==(160,160),
            "Retrato exato Morty indisponível.")
    return {**out,HELPER:raw,PBS:roster_pbs(),FRONT_ALIAS:front,
            DRIVER:a.o.read(a.ci.ROOT,CONTROLS,limit=8000)}

def compile_stage():
    def row(team):
        spec,level,item,moves=team
        return f"[:{spec},{level},"+("nil" if item is None else ":"+item)+",["+",".join(":"+m for m in moves)+"]]"
    team="["+",".join(map(row,TEAM))+"]"
    return prev.compile_stage()+f'''  File.binwrite("{a.PHASE}","ECRUTEAK_MORTY_COMPILE_ORIGINAL_ROSTER")
  typefile="Data/trainer_types.dat"
  types=load_data(typefile)
  stock=types.fetch(:{SOURCE_TYPE})
  raise "Unrecognized or already assigned stock type" unless stock.id==:{SOURCE_TYPE} &&
    stock.gender==0 && stock.base_money==30 && !types.key?(:{TYPE})
  aliases=types.dup
  copy=Marshal.load(Marshal.dump(stock))
  copy.instance_variable_set(:@id,:{TYPE})
  aliases[:{TYPE}]=copy
  save_data(aliases,typefile)
  GameData::TrainerType.load
  reloaded=load_data(typefile)
  raise "Other classes changed" unless reloaded.size==types.size+1 &&
    types.all? {{ |k,v| Marshal.dump(v)==Marshal.dump(reloaded.fetch(k)) }}
  f="Data/trainers.dat"
  required=load_data(f)
  Compiler.send(:compile_trainers,"{PBS}")
  trainers=load_data(f)
  key=[:{TYPE},"Morty",0]
  raise "Unexpected trainer or collision" unless trainers.keys==[key] && !required.key?(key)
  tr=trainers.fetch(key)
  raise "Morty's exact original four or items/moves missing" unless tr.items==[:HYPERPOTION,:HYPERPOTION] &&
    tr.pokemon.map {{ |p| p.values_at(:species,:level,:item,:moves) }}=={team}
  save_data(required.merge(trainers),f)
  actual=load_data(f)
  raise "Other trainers changed" unless actual.size==required.size+1 &&
    required.all? {{ |k,v| Marshal.dump(v)==Marshal.dump(actual.fetch(k)) }}
  File.binwrite("{MARK}","BLUE_JOHTO_ECRUTEAK_V1_READY")
'''

def config(token,ids):
    return prev.config(token,ids).replace(b"JOHTO_ECR_MARTHA_CONFIG_V1",b"JOHTO_ECR_MORTY_CONFIG_V1",1)

def proof(raw,token,ids):
    REQUIRE(len(raw)<1600 and raw.endswith(b"\n"),"Recibo Morty inválido.")
    ls=raw.decode("ascii").splitlines()
    REQUIRE(len(ls)==11 and ls[:2]==["JOHTO_ECR_MORTY_RESULT_V1",token] and
        all(re.fullmatch(r"(?:0|[1-9][0-9]{0,3})(?:,(?:0|[1-9][0-9]{0,3}))*",s) for s in ls[2:]),"Wire inválido.")
    c,_,g=ids; rs=[list(map(int,s.split(","))) for s in ls[2:]]
    REQUIRE(rs[:4]==[[g,*prev.STANCE],LEGS,[g,*STANCE,0,0,0],[g,*STANCE,3,0,0]] and
        len(rs[4])==7 and rs[4][:6]==[1,1,0,0,0,0] and 4<=rs[4][6]<=9 and
        rs[5:]==[[g,*STANCE,4,1,1],[g,*STANCE,2,1,1],[g,*vest.EXIT,c,*vest.STREET],[68,68,1,0]],
        "Não provou quatro velas, quatro KOs, Fog única e retorno.")
    return {"native_morty_trainer_key":31,"native_morty_team":TEAM,"native_morty_items":ITEMS,
        "native_morty_four_kos":True,"native_regional_fog_awarded_once_after_outcome":True,
        "native_player_badges_unchanged":True,"all_four_prior_candles_preserved":True,
        "native_walk_steps":68,"synthetic_autosaves":0}

if __name__=="__main__":
    try: gold.run(sys.modules[__name__])
    except (OSError,ValueError,KeyError,RuntimeError,TypeError,AttributeError,subprocess.SubprocessError) as e:
        print("Johto Morty não completou: "+str(e),file=sys.stderr)
        sys.exit(1)
