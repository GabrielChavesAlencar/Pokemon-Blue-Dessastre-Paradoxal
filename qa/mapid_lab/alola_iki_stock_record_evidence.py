"""Source-only preflight for native capabilities behind the owned AL01c scene."""
from hashlib import sha1
import json
from pathlib import Path
import re
import struct
import sys
import zlib

from alola_bridge_rescue_rule import require
from alola_welcome_iki_gate import IKI
from server.ruby_marshal import loads

STOCK_PINS = {
    "Scripts.rxdata": (1_081_746, "0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35"),
    "PluginScripts.rxdata": (1_260_866, "b3d777e59e766b6008cc1944873b39ca82fc5c27"),
    "NPC_USUM_Kukui.png": (7_770, "7c41dc36def64666fc2aebd29c701fd9f55e67e6"),
}
PASSPORT_TOKEN = re.compile(r"\b(?:trainer[ _-]*)?passport\b|has_?passport|trainer_?passport", re.I)


def pin(raw, item, digest=None, size=None):
    require(type(raw) is bytes and (size is None or len(raw)==size),
            "wrong byte length for " + item)
    require(sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()==digest,
            "wrong Git blob for " + item)


def inflate(raw, limit):
    obj = zlib.decompressobj()
    decoded = obj.decompress(raw,limit+1)
    require(len(decoded)<=limit and obj.eof and not obj.unused_data and not obj.unconsumed_tail,
            "compressed script is truncated, has trailing bytes, or exceeds the source cap")
    return decoded.decode("utf-8-sig")


def capsule(core_raw, plugs_raw, kukui_raw, layout_raw):
    for name,raw in zip(STOCK_PINS, (core_raw,plugs_raw,kukui_raw),strict=True):
        size,digest=STOCK_PINS[name]
        pin(raw,name,digest,size)
    pin(layout_raw,"Iki layout","e5ea90b336f8bc4e4361c3d8fff4462c70c7a2d0")
    layout=json.loads(layout_raw)
    require(layout["id"]==6000 and layout["key"]==IKI and layout["size"]==[29,27],
            "wrong owned Iki baseline")
    require(kukui_raw[:16]==b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" and
            struct.unpack(">IIBBBBB",kukui_raw[16:29])==(256,256,8,6,0,0,0),
            "unexpected exact Kukui character sheet format")

    names=("Player","Player_Pokedex","UI_PauseMenu","UI_TrainerCard")
    packages=loads(core_raw)
    scripts={}
    hits=[]
    for _,name,code in packages:
        section=name.decode("utf-8")
        script=inflate(code,1_000_000)
        if section in names:
            require(section not in scripts,"duplicate core scene")
            scripts[section]=script
        if PASSPORT_TOKEN.search(script):
            hits.append(section)
    require(set(scripts)==set(names),"required stock scene source is missing")

    bundle=loads(plugs_raw)
    require(len(bundle)==57,"stock plugin inventory changed")
    total=0
    for name,_,files in bundle:
        for pathname,archive in files:
            source=inflate(archive,4_000_000)
            total+=1
            if PASSPORT_TOKEN.search(source):
                hits.append(name.decode("utf-8")+":"+pathname.decode("utf-8"))

    player,dex,pause,card=(scripts[k] for k in names)
    require(re.search(r"^\s*attr_accessor\s+:has_pokedex\s*$",player,re.M) is not None
            and re.search(r"^\s*@pokedex\s+= Pokedex\.new\s*$",player,re.M) is not None
            and re.search(r"^\s*@has_pokedex\s+= false\s*$",player,re.M) is not None,
            "existing Dex object and obtain flag are not distinct in the source")
    pred=r"\$player\.has_pokedex\s*&&\s*\$player\.pokedex\.accessible_dexes\.length\s*>\s*0"
    require(re.search(pred,pause) is not None and "self.seen_any?(dex_list_to_check)" in dex
            and "def unlock(dex)" in dex and "if dex < 0 || dex > @unlocked_dexes.length - 1" in dex,
            "source does not confirm the visibility conditions and unstable-index guard")
    trainer_card=pause.split("MenuHandlers.add(:pause_menu, :trainer_card, {",1)[1].split("\n})",1)[0]
    require('"condition"' not in trainer_card and "PokemonTrainerCard_Scene.new" in trainer_card
            and "$player.public_ID" in card and "$player.name" in card and not hits,
            "Passport-like control found, or baseline Trainer Card contract changed")
    return {
        "iki_id":6000, "kukui_blob":STOCK_PINS["NPC_USUM_Kukui.png"][1], "sheet_frame":[64,64],
        "core_sections_audited":len(packages), "plugins_audited":len(bundle), "plugin_files_audited":total,
        "pokedex_storage":"Player.has_pokedex", "preserve_pokedex_object":True,
        "requires_accessible_dex_for_menu":True, "automatic_dex_unlock_allowed":False,
        "stock_card_is_passport":False, "passport_award_verified":False,
        "scene_bound":False, "native":False, "installed":False,
    }


def read_source(directory):
    directory=Path(directory)
    return tuple((directory/file).read_bytes() for file in STOCK_PINS)


if __name__=="__main__":
    print(json.dumps(capsule(*read_source(sys.argv[1]),Path(sys.argv[2]).read_bytes()),sort_keys=True))
