"""Regional QA binding: stable access independently of first-visit dialogue."""
from __future__ import annotations

from copy import copy
import json
import subprocess

from qa.unified_campaign import johto_native_overlay as o
from qa.unified_campaign import johto_route32_south_audit as geo
from qa.unified_campaign import johto_slowpoke_well_trial as well
from server.ruby_marshal import loads, text

REQUIRE=o.REQUIRE
AZALEA_NAME="JH_WELL_STORY_QA_KURT"
KURT=(24,19)
STANCE=(24,20)
KURT_SPRITE="NPC_HGSS_Kurt"
SPRITE_PATH=f"Graphics/Characters/{KURT_SPRITE}.png"
SPRITE_BLOB="37933d1b73c86b9622f5e1d9658310f099c11133"
HGSS_KURT_URL=well.ZONE_URL+"158_T23R0501.json"
HGSS_KURT_BLOB="d9b9bf6d89142793cebb3dc3e9bd24836b375db7"
KURT_SCRIPT="BlueJohtoAzalea.kurt"
ACCESS=('BlueJohtoAzalea.earned?(BlueJohtoAzalea::PREVIOUS_BADGE) && '
        'BlueJohtoAzalea.progress&.fetch("azalea_kurt_met", false) == true')
INITIAL_CALLBACK="BlueJohtoAzalea.well_entrance"
DENIAL="JohtoWellGateNativeCheck.denied"
WALKS=[16,40,29,1,1,29,29,1,1,14,3,4,14,1,14,3,4,14,14,16]
NATIVE_STEPS=sum(WALKS)+2
SOURCES={
    "scripts/battle_polish/Regions.rb":("14499a2903caf0ed3b0340d88c509dbdf7af3f09","Data/blue-johto-well-regions.rb"),
    "scripts/regions/JohtoPilot.rb":("f979a02711a8e5606fbb88757bfd0598f6146682","Data/blue-johto-well-pilot.rb"),
    "scripts/regions/JohtoAzalea.rb":("50a812f6e3bc6898adf1abbee9d9e4ad45f7f5e1","Data/blue-johto-well-azalea.rb"),
}
REGISTRY="site/public/data/regions.json"
REGISTRY_BLOB="6bc73ad2108f55eed67b714bd68a7a230705c9da"
GENERATE="scripts/regions/runtime.py"
GENERATE_BLOB="84c08cc256247d1eab2e337a26c6913cb4209618"
REGISTRY_PROBE="Data/blue-johto-well-registry.rb"
MODULES=(REGISTRY_PROBE,*(target for _,target in SOURCES.values()))
COMMANDS=(111,355,201,0,411,355,0,412,0)
INDENTS=(0,1,1,1,0,1,1,0,0)


def checked_story(root,git):
    def exact(rel,sha):
        REQUIRE(git(root,"rev-parse",f"HEAD:{rel}")==sha,
                f"Fonte de história Johto mudou: {rel}")
        raw=subprocess.run(["git","cat-file","blob",sha],cwd=root,stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE,check=True,timeout=10).stdout
        REQUIRE(0<len(raw)<32_000,"Blob regional não está dentro do limite.")
        return raw

    registry=json.loads(exact(REGISTRY,REGISTRY_BLOB))
    REQUIRE("ZEPHYR" in registry["regions"]["JOHTO"]["milestones"] and
            "JOHTO" in registry["circuit"],"Registro fonte não reconhece a Zephyr de Johto.")
    # Call the exact pure serializer only, not the installer/planner.
    namespace={}
    exec(compile(exact(GENERATE,GENERATE_BLOB),GENERATE,"exec"),namespace)
    normalized=namespace["ruby_literal"](registry)
    generated=("module BlueRegionData\n  REGISTRY = "+normalized+
               "\n  DECADES_VERIFIED = false\nend\n").encode("ascii")
    return {REGISTRY_PROBE:generated,
            **{target:exact(rel,sha) for rel,(sha,target) in SOURCES.items()}}


def verify_kurt_sprite(game,git,revision):
    REQUIRE(git(game,"rev-parse",f"{revision}:{SPRITE_PATH}")==SPRITE_BLOB and
            git(game,"hash-object","--no-filters",SPRITE_PATH)==SPRITE_BLOB,
            "Sprite nativo de Kurt ausente ou divergente.")
    REQUIRE(o.read(game,SPRITE_PATH,limit=64_000).startswith(b"\x89PNG\r\n\x1a\n"),
            "Arte de Kurt não é PNG nativo.")


def stage_on_town(payload,ids,tools):
    _,town,_,_=ids
    classes,page,_,ruby,marshal,_=tools
    rel=f"Data/Map{town:03d}.rxdata"
    town_map=loads(payload[rel])
    geometry_only=copy(town_map)
    geometry_only.attrs={**town_map.attrs,"@events":{}}
    grid=geo.Ground(geometry_only,loads(payload[o.TILES]))
    REQUIRE(geo.tile_stack(grid,KURT)==(1377,396) and geo.tile_stack(grid,STANCE)==(1510,) and
            geo.walk(grid,well.EDGE_A,(well.WELL_TRIGGER,KURT)).get(STANCE)==40 and
            geo.walk(grid,well.WELL_TRIGGER,(KURT,)).get(STANCE)==29 and
            geo.walk(grid,STANCE,(KURT,)).get(well.WELL_TRIGGER)==29,
            "O caminho e a fachada proposta de Kurt divergem da revisão.")
    events=town_map.attrs["@events"]
    door=events[1].attrs["@pages"][0]
    warp=door.attrs["@list"][0]
    REQUIRE(tuple(events)==(1,) and door.attrs["@trigger"]==1 and warp.attrs["@code"]==201,
            "Porta anterior não tem o contrato geométrico exato.")
    def command(code,indent,*params):
        return ruby("RPG::EventCommand",code=code,indent=indent,parameters=list(params))
    ops=(command(111,0,12,ACCESS.encode("ascii")),
         command(355,1,INITIAL_CALLBACK.encode("ascii")),
         command(201,1,*warp.attrs["@parameters"]),
         command(0,1),
         command(411,0),
         command(355,1,DENIAL.encode("ascii")),
         command(0,1),
         command(412,0),
         command(0,0))
    REQUIRE(tuple(x.attrs["@code"] for x in ops)==COMMANDS and
            tuple(x.attrs["@indent"] for x in ops)==INDENTS,"Lista de comandos inválida.")
    door.attrs["@list"]=list(ops)
    # Deliberate exterior stand-in: exact HGSS room is absent from donor.
    actor=page(script=KURT_SCRIPT,sprite=KURT_SPRITE,touch=False)
    REQUIRE(actor.attrs["@trigger"]==0 and actor.attrs["@through"] is False and
            text(actor.attrs["@graphic"].attrs["@character_name"])==KURT_SPRITE,
            "Kurt precisa ser um NPC acionado por interação.")
    events[2]=ruby("RPG::Event",id=2,name=AZALEA_NAME.encode("ascii"),
                  x=KURT[0],y=KURT[1],pages=[actor])
    raw=marshal(town_map,classes)
    decoded=loads(raw)
    REQUIRE(decoded==town_map and all(decoded.attrs[k]==v for k,v in geometry_only.attrs.items()
                                      if k!="@events"),
            "Azalea QA perdeu terreno/atributos durante montagem.")
    return {rel:raw}
