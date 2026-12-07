"""Prove the existing Violet Center interior action, without claiming a Violet door."""
from collections import deque
from copy import deepcopy
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from johto_jv05_violet_gym_approach_floor import ROOT, INSIDE_SHA, PAL_BLOB, require
from johto_jv01_elm_composed_floor import fetch_exact_author_archive
from build_johto_violet_stage11 import (EVENT_CLASSES, event_page, passage_grid, read_json,
                                      room_grid, ruby, serialize, table_values, validate_contract)
from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_violet_gym as gym
from server.ruby_marshal import RubyData, RubyObject, loads, text

BRANCH = "qa/mapid-johto-violet-center-action"
SYMBOL = "JOHTO_VIOLET_POKEMON_CENTER"
CLERK = "JH_VIOLET_CENTER_CLERK"
SPRITE = "NPC_DPP_PokeCenter_Nurse"
SPRITE_BLOB = "b2431baa601ab85d11aaa504bcb2c16e9c057efd"
ACTION = "BlueJohtoViolet.center_clerk"
RUBY_PROBE = """
load ARGV.shift
load ARGV.shift
def BlueJohtoPilot.progress; $progress; end
def pbSetPokemonCenter; $calls << :set_center; end
def pbMEPlay(name); $calls << [:me, name]; end
def pbMessage(message); $calls << [:message, message]; end
def _INTL(message); message; end
class ProbePlayer
  attr_accessor :party
  def heal_party; $calls << :heal_party; end
end
def expect_action(code, progress, party, expected)
  $calls = []
  $progress = progress
  $player = party.nil? ? nil : ProbePlayer.new
  $player.party = party if $player
  eval(code, TOPLEVEL_BINDING, "(compiled authored Action script)", 1)
  raise "unexpected clerk effects: #{$calls}" unless $calls == expected
end
code=ARGV.fetch(0)
expect_action(code, nil, [:mon], [])
expect_action(code, {}, nil, [])
expect_action(code, {}, [], [])
expect_action(code, {}, [:mon], [:set_center, :heal_party, [:me, "Pkmn healing"],
  [:message, "Enfermeira: Seus Pokémon estão recuperados!"]])
"""


def blob_sha(raw):
    return sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()


def one(rows):
    require(len(rows)==1, "ambiguous or missing authored Center row")
    return rows[0]


def position(row):
    return row["x"], row["y"]


def route(walkable, start, destination, excluded):
    visited={start: None}
    todo=deque([start])
    while todo:
        p=todo.popleft()
        if p==destination:
            path=[]
            while p is not None:
                path.append(p)
                p=visited[p]
            return path[::-1]
        x,y=p
        for q in ((x,y-1),(x+1,y),(x,y+1),(x-1,y)):
            if q not in visited and q not in excluded and walkable(*q):
                visited[q]=p
                todo.append(q)
    raise ValueError("no original walkable route from the authored arrival to a facing Action cell")


def prove(game, stage):
    spec=read_json(ROOT/"data/regions/johto-stage11-violet.json")
    validate_contract(spec)
    row=one([r for r in spec["interiors"] if r["symbol"]==SYMBOL])
    npc=one([r for r in spec["npcs"] if r["source"]==SYMBOL])
    arrive=one([r for r in spec["warps"] if r["target"]==SYMBOL])
    leave=one([r for r in spec["warps"] if r["source"]==SYMBOL])
    require((row["width"],row["height"],row["kind"])==(20,16,"center") and
            (npc["key"],npc["handler"],npc["sprite"])==(CLERK,ACTION,SPRITE),
            "original project-owned Center or clerk spec differs")
    require((position(arrive),tuple(leave["arrival"]))==(gym.THRESHOLD,gym.OUTSIDE),
            "review the exterior allocation again; prior Center/Gym collision no longer matches evidence")
    require(sha256((game/"Graphics/Tilesets/Inside.png").read_bytes()).hexdigest()==INSIDE_SHA and
            blob_sha((game/"Data/Tilesets.rxdata").read_bytes())==PAL_BLOB and
            blob_sha((game/f"Graphics/Characters/{SPRITE}.png").read_bytes())==SPRITE_BLOB,
            "reviewed native Inside/sprite pins differ")
    manifest=read_json(stage/"johto-stage.json")
    require(manifest["sandbox_preview_ids_only"] is True and len(manifest["maps"])==77,
            "expected exact audited opening preview, not a legacy slot assumption")
    home=one([m for m in manifest["maps"] if m["symbol"]=="JOHTO_NEW_BARK_PLAYER_HOME_1F"])
    template_id=home["destination_id"]
    require(type(template_id) is int and 600<=template_id<=999,"bad disposable template reference")
    template=stage/"Data"/f"Map{template_id:03d}.rxdata"
    house=template.read_bytes()
    authored_tiles=(stage/"Data/Tilesets.rxdata").read_bytes()
    tiles=loads(authored_tiles)
    room=loads(house)
    require(room.name=="RPG::Map", "previous authored template not an RMXP map")
    tid=room.attrs["@tileset_id"]
    require(type(tid) is int and 0<tid<len(tiles) and
            text(tiles[tid].attrs["@tileset_name"])=="Inside", "template lacks original Inside palette")
    native=one([t for t in loads((game/"Data/Tilesets.rxdata").read_bytes())
                if isinstance(t,RubyObject) and text(t.attrs["@tileset_name"])=="Inside"])
    require(all(tiles[tid].attrs[f]==native.attrs[f] for f in ("@passages","@priorities","@terrain_tags")),
            "authored palette behavior no longer equals original Inside")
    _,flags=table_values(native.attrs["@passages"].data,dimension=1)
    original_grid=room_grid(row["kind"],flags,row["width"],row["height"])
    x,y=position(npc)
    page=event_page(script=npc["handler"],sprite=npc["sprite"])
    nurse=ruby("RPG::Event",id=2,name=npc["key"].encode("ascii"),x=x,y=y,pages=[page])
    # The unambiguously authored exit EVENT is an obstacle for this approach probe.
    # Do not instantiate its conflicting exterior transfer at all.
    room.attrs.update({"@width":row["width"],"@height":row["height"],
                       "@events":{2:nurse},"@encounter_list":[],
                       "@autoplay_bgm":False,"@autoplay_bgs":False,
                       "@data":RubyData("Table",original_grid)})
    for sound in ("@bgm","@bgs"):
        if isinstance(node:=room.attrs.get(sound),RubyObject):
            node.attrs["@name"]=b""
    room_raw=serialize(room,EVENT_CLASSES)
    actual=loads(room_raw)
    require(actual==room and actual.attrs["@data"].data==original_grid, "Marshal altered the authored room")
    evt=one(list(actual.attrs["@events"].values()))
    p=one(evt.attrs["@pages"]).attrs
    instructions=[(op.attrs["@code"],op.attrs["@parameters"]) for op in p["@list"]]
    require(text(evt.attrs["@name"])==CLERK and (evt.attrs["@x"],evt.attrs["@y"])==(x,y) and
            p["@trigger"]==0 and p["@through"] is False and p["@move_type"]==0 and
            text(p["@graphic"].attrs["@character_name"])==SPRITE and
            instructions==[(355,[ACTION.encode("ascii")]),(0,[])],
            "clerk no longer has its single stable Action script")
    start=tuple(arrive["arrival"])
    front=(x,y+1)
    blocked={(x,y),position(leave)}
    walk,connected=passage_grid(actual,tiles)
    require(start not in blocked and front not in blocked and walk(*start) and walk(*front)
            and p["@graphic"].attrs["@direction"]==2, "invalid south-side facing start or arrival")
    path=route(walk,start,front,blocked)
    require(path[0]==start and path[-1]==front and not set(path)&blocked,
            "route crossed clerk or internal exit")
    subprocess.run(["ruby","-e",RUBY_PROBE,str(ROOT/"scripts/regions/JohtoPilot.rb"),
                    str(ROOT/"scripts/regions/JohtoViolet.rb"),text(instructions[0][1][0])],check=True)
    require(template.read_bytes()==house and
            (stage/"Data/Tilesets.rxdata").read_bytes()==authored_tiles,
            "proof changed source room or palette")
    return {"shape":[row["width"],row["height"],3],"clerk":list((x,y)),
            "arrival":list(start),"action_cell":list(front),"route_steps":len(path)-1,
            "native_static_connected":connected((start,front)), "heal_stub_cases":4,
            "sole_action_script":ACTION,"room_sha256":sha256(room_raw).hexdigest(),
            "exterior_conflict_with_actual_gym":list(gym.THRESHOLD),
            "exterior_transfers_created":0,"registered_ids":0,"installed_maps_written":0,
            "native_engine_run":False,"author_sprites_or_maps_published":False}


def main(root):
    temp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    root=root.resolve(strict=True)
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
            os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
            "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/"+BRANCH and root.is_relative_to(temp) and
            root.name.startswith("blue-johto-native-"), "disposable isolated GitHub Linux runner only")
    seven=Path(shutil.which("7z")).resolve(strict=True)
    read=lambda archive,members:geometry.sevenzip_reader(seven,archive,members)
    geometry.prepare(root/".blue-work",read=read,fetch=fetch_exact_author_archive)
    preview.prepare_preview(root,project=ROOT,compact_paths=True)
    stage,receipt=opening.prepare(root,project=ROOT,read=read,compact_paths=True)
    require(receipt["can_install"] is False,"expected original disposable source stage")
    print("JOHTO_VIOLET_CENTER_SOURCE_ACTION_PROOF "+json.dumps(prove(root/"game",stage),sort_keys=True),flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]))
