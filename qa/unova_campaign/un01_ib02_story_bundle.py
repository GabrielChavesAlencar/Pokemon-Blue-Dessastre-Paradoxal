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
        scripts.append(raw)
    calls,art=set(),set()
    for number in sorted(MAPS):
        world=loads((game/f"Data/Map{number}.rxdata").read_bytes())
        for event in world.attrs["@events"].values():
            for page in event.attrs["@pages"]:
                direct=set()
                for cmd in page.attrs["@list"]:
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
    require(calls<=declared|LEGACY and declared-{b"BlueUnovaCaptureDemo"}<=calls,
            "compiled handler mismatch: missing="+repr(sorted(calls-declared-LEGACY))+
            " unused="+repr(sorted(declared-calls)))
    raw=b"# Candidate Unova BW1 handlers; disposable QA only.\n"+b"\n".join(scripts)+b"\n"
    return raw,{"modules":len(declared),"scripted_actors":len(art),"script_sha256":sha256(raw).hexdigest()}
