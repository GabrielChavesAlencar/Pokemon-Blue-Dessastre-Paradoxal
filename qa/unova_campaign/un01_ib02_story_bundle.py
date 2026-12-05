"""Build/audit the tested BW1 handlers against an owned disposable overlay."""
from hashlib import sha256
from pathlib import Path
import re

from source_inventory import loads, require
from un01_ib02_unova_overlay import MAPS

FILES=(
    "un02_bianca_scene.rb","un02_juniper_lab.rb","un02_town_map.rb","un02_route1_group.rb",
    "un02_capture_reward.rb","un02_capture_demo.rb","un02_accumula_center.rb",
    "un02_plasma_speech.rb","un02_starter_gift.rb","un02_n_first_battle.rb",
    "un02_bianca_first_battle.rb","un02_cheren_first_battle.rb","un02_mom_xtransceiver.rb",
    "un02_route2_passability.rb","un02_route2_shoes.rb","un03_route2_bianca.rb",
)
LEGACY={b"BlueUnovaOpeningStory"}
# Required calls exist in real compiled maps; the capture demo is invoked by a handler.
MODULE=re.compile(rb"(?m)^module (BlueUnova[A-Za-z0-9_]+)\b")
CALL=re.compile(rb"\b(BlueUnova[A-Za-z0-9_]+)(?=[:.])")
SOURCE=Path(__file__).resolve().parent

def integrated_demo(raw):
    # The integrated wild-battle pipeline may replace the seed Pokémon.
    # Configure and identify the actual Patrat after the native send-out.
    start=b"      battle.send(:pbStartBattleSendOut,sendouts)\n"
    identity=b"caught[0].equal?(target)"
    require(raw.count(start)==1 and raw.count(identity)==1,"Patrat demonstration framing drift")
    setup=b"""      lesson_target=battle.battlers[1]
      return false unless lesson_target && lesson_target.pokemon &&
                          lesson_target.pokemon.species==:PATRAT && !lesson_target.fainted?
      active_patrat_id=lesson_target.pokemon.personalID
      lesson_target.hp=1
      lesson_target.status=:SLEEP
"""
    verdict=b"caught[0].species==:PATRAT && caught[0].personalID==active_patrat_id && caught[0].poke_ball==:POKEBALL"
    return raw.replace(start,start+setup,1).replace(identity,verdict,1)


def compose(game):
    scripts=[]
    declared=set()
    for name in FILES:
        raw=(SOURCE/name).read_bytes().replace(b"\r\n",b"\n")
        modules=MODULE.findall(raw)
        require(len(modules)==1 and modules[0] not in declared|LEGACY and
                b"Game.start_new" not in raw and b"SaveData::SAVE_DIR" not in raw,
                "invalid or duplicate candidate handler: "+name)
        declared.add(modules[0])
        scripts.append(integrated_demo(raw) if name=="un02_capture_demo.rb" else raw)
    calls,art=set(),set()
    edges=[]
    for number in sorted(MAPS):
        world=loads((game/f"Data/Map{number}.rxdata").read_bytes())
        for event in world.attrs["@events"].values():
            for page in event.attrs["@pages"]:
                direct=set()
                for cmd in page.attrs["@list"]:
                    if page.attrs["@trigger"]==1 and cmd.attrs["@code"]==201:
                        mode,target,x,y,*_=cmd.attrs["@parameters"]
                        require(mode==0 and target in MAPS,"prologue door escaped its verified ownership")
                        edges.append({b"source":number,b"event":event.attrs["@id"],
                                      b"threshold":[event.attrs["@x"],event.attrs["@y"]],
                                      b"destination":target,b"arrival":[x,y]})
                    if cmd.attrs["@code"] in (111,355,655):
                        for arg in cmd.attrs["@parameters"]:
                            if isinstance(arg,bytes):
                                direct.update(CALL.findall(arg))
                            elif isinstance(arg,str):
                                direct.update(CALL.findall(arg.encode("utf-8")))
                if direct:
                    calls.update(direct)
                    char=page.attrs["@graphic"].attrs["@character_name"]
                    if char:
                        actor=char.decode("utf-8") if isinstance(char,bytes) else char
                        require(re.fullmatch(r"[A-Za-z0-9_ .()-]+",actor) is not None and
                                (game/f"Graphics/Characters/{actor}.png").is_file(),
                                "scripted actor missing from verified runtime: "+actor)
                        art.add(actor)
    route=(SOURCE/"un01_ib02_route1_entry.rb").read_bytes().replace(b"\r\n",b"\n")
    require(MODULE.findall(route)==[b"BlueUnovaRoute1Entry"] and b"BlueUnovaRoute1Entry" in calls,
            "owned BW1 Route 1 guard missing")
    require(calls<=declared|LEGACY|{b"BlueUnovaRoute1Entry"} and declared-{b"BlueUnovaCaptureDemo"}<=calls,
            "compiled handler mismatch: missing="+repr(sorted(calls-declared-LEGACY))+
            " unused="+repr(sorted(declared-calls)))
    topology={(edge[b"source"],edge[b"destination"]) for edge in edges}
    require(len(edges)==len(topology)==16 and
            {(4002,4001),(4001,4000),(4000,4001),(4001,4002)}<=topology and
            all((dst,src) in topology for src,dst in topology),"prologue doors are not the owned reciprocal graph")
    config={b"edges":edges,b"spawn":[4000,8,6],b"owner":b"unova-ib02"}
    bridge=(SOURCE/"un01_ib02_bedroom_prize.rb").read_bytes().replace(b"\r\n",b"\n")
    require(MODULE.findall(bridge)==[b"BlueUnovaBedroomPrize"],"wrong integration helper")
    demo=(SOURCE/"un01_ib02_route1_demo.rb").read_bytes().replace(b"\r\n",b"\n")
    require(MODULE.findall(demo)==[b"BlueUnovaRoute1Demo"],"wrong Route 1 demo bridge")
    graphics=(SOURCE/"un01_ib02_original_art.rb").read_bytes().replace(b"\r\n",b"\n")
    require(MODULE.findall(graphics)==[b"BlueUnovaOriginalPlaceholders"],"wrong visual alias")
    raw=b"# Candidate Unova BW1 handlers; disposable QA only.\n"+b"\n".join(scripts+[bridge,route,demo,graphics])+b"\n"
    return raw,{"modules":len(declared),"scripted_actors":len(art),"script_sha256":sha256(raw).hexdigest(),
                "audited_directions":len(edges),"integration_helpers":4},config
