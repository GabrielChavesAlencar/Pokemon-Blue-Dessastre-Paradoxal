"""Detached Alola overlay admission for the Windows 991-map recipe.

Input is a compiled disposable copy; output is an in-memory proposal only.
No title/profile setting, save, disk mutation or installed-game authority.
"""
from hashlib import sha256
import re

from alola_route03_native_admission import admit
from galar_postwick_pilot import safe_file
from alola_trainers_school import serialize
from server.ruby_marshal import RubyObject,loads

ALOLA={6012:"Route 3 north",6036:"Melemele Meadow",6037:"Seaward Cave"}
COLD={6011,6032,6038}
DATA_REGISTRY="Data/MapInfos.rxdata"
STATIC=("Data/map_connections.dat","Data/map_metadata.dat","Data/Tilesets.rxdata",
        "Data/Scripts.rxdata","Data/PluginScripts.rxdata")
ANCHORS={276,306,1074}


def need(ok,message):
    if not ok:
        raise ValueError(message)


def baseline_index(index):
    need(type(index) is dict and len(index)==991 and
         all(type(i) is int and 1<=i<=10000 for i in index) and ANCHORS<=index.keys(),
         "not the compiled Windows 991-map baseline")
    need(set(index).isdisjoint(set(ALOLA)|COLD),"Alola IDs already present")
    for val in index.values():
        need(type(val) is RubyObject and val.name=="RPG::MapInfo"
             and type(val.attrs.get("@order")) is int,"invalid compiled MapInfo entry")
    return index


def indexed_files(names,index):
    seen={}
    for filename in names:
        m=re.fullmatch(r"map([0-9]+)\.rxdata",filename,re.I)
        if m:
            key=int(m[1])
            need(key not in seen,"ambiguous aliases in baseline map files")
            seen[key]=filename
    need(set(seen)==set(index),"physical files are not exactly the original index")
    return seen


def plan_patch(before, payload):
    orig=baseline_index(loads(before))
    need(type(payload) is dict and set(payload)==set(ALOLA),"wrong detached Alola map set")
    out=dict(orig)
    for mid,name in ALOLA.items():
        map_record=loads(payload[mid])
        ids={6012:{902},6036:{901,902},6037:{901}}[mid]
        need(type(map_record) is RubyObject and map_record.name=="RPG::Map" and
             set(map_record.attrs["@events"])==ids and not map_record.attrs["@encounter_list"] and
             map_record.attrs["@autoplay_bgm"] is False and map_record.attrs["@autoplay_bgs"] is False,
             "unexpected event, encounter or audio in scratch-only overlay")
        out[mid]=RubyObject("RPG::MapInfo",{"@name":f"[Alola QA] {name}".encode("ascii"),
            "@parent_id":0,"@order":max(r.attrs["@order"] for r in out.values())+1,
            "@expanded":False,"@scroll_x":0,"@scroll_y":0})
    encoded=serialize(out)
    result=loads(encoded)
    need(len(result)==994 and set(result)==set(orig)|set(ALOLA) and
         all(result[i]==x for i,x in orig.items()),"new records changed existing metadata")
    return {DATA_REGISTRY:encoded,**{f"Data/Map{i}.rxdata":blob for i,blob in payload.items()}}


def inspect(game):
    """Read-only. Does not mount the proposed maps, and returns no user file data."""
    game=game.resolve(strict=True)
    before=safe_file(game,DATA_REGISTRY,4_000_000)
    idx=baseline_index(loads(before))
    physical=indexed_files((p.name for p in (game/"Data").iterdir()),idx)
    tables={n:sha256(safe_file(game,n,48_000_000)).hexdigest() for n in STATIC}
    maps={mid:sha256(safe_file(game,"Data/"+name,8_000_000)).hexdigest()
          for mid,name in physical.items()}
    payload, audit=admit(game)
    need(audit["checked_actions"]==4 and audit["lower_cave_open"] is False and
         audit["maps_written"]==0 and not audit["native"],"map recipe was not detached")
    files=plan_patch(before,payload)
    need(safe_file(game,DATA_REGISTRY,4_000_000)==before and
         all(sha256(safe_file(game,n,48_000_000)).hexdigest()==d for n,d in tables.items()) and
         all(sha256(safe_file(game,"Data/"+physical[mid],8_000_000)).hexdigest()==d
             for mid,d in maps.items()),"read-only admission observed a change to its input")
    return files,{"input_maps":len(maps),"proposal_maps":len(maps)+len(ALOLA),
        "proposed_ids":sorted(ALOLA),"properties_unchanged":len(tables),
        "existing_maps_unchanged":len(maps),"native":False,"files_written":0,
        "title_changed":False,"installed":False}
