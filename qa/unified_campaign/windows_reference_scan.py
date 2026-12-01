"""Collect typed Windows MapID evidence from a disposable, unmodified base."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

from qa.unified_campaign import preflight
from qa.unified_campaign.johto_mapping import (
    attributes, DYNAMIC_EVENT_CODES, map_id, RemapBlocked, SAFE_EVENT_CODES,
)
from server.ruby_marshal import loads
from qa.unified_campaign.windows_native_references import native_layers

MAX_CORPUS = 256_000_000


def part(commands, location, record, unresolved):
    if not isinstance(commands,list):
        raise RemapBlocked("malformed_event_command_list",location)
    for index,cmd in enumerate(commands,1):
        where=f"{location}/command{index}"
        data=attributes(cmd,"RPG::EventCommand",where)
        code,args=data.get("@code"),data.get("@parameters")
        if type(code) is not int or not isinstance(args,list):
            raise RemapBlocked("malformed_event_command",where)
        if code==201:
            if len(args)!=6 or any(type(v) is not int for v in args) or args[0] not in (0,1):
                unresolved("malformed_transfer",where)
            elif args[0]!=0:
                unresolved("variable_transfer",where)
            elif not map_id(args[1]):
                unresolved("transfer_target_outside_namespace",where)
            else:
                record("direct_transfer",args[1],where)
        elif code in DYNAMIC_EVENT_CODES:
            unresolved(DYNAMIC_EVENT_CODES[code],where)
        elif code==209:
            if len(args)!=2:
                unresolved("malformed_move_route",where)
            else:
                moves(args[1],where,unresolved)
        elif code==509:
            if len(args)!=1:
                unresolved("malformed_move_command",where)
            else:
                move(args[0],where,unresolved)
        elif code not in SAFE_EVENT_CODES:
            unresolved("unknown_event_command",where)


def move(cmd,where,unresolved):
    op=attributes(cmd,"RPG::MoveCommand",where)
    code=op.get("@code")
    if type(code) is not int or not 0<=code<=45 or not isinstance(op.get("@parameters"),list):
        unresolved("unknown_move_command",where)
    elif code==45:
        unresolved("move_route_script_unreviewed",where)


def moves(route,where,unresolved):
    steps=attributes(route,"RPG::MoveRoute",where).get("@list")
    if not isinstance(steps,list):
        raise RemapBlocked("malformed_move_route",where)
    for op in steps:
        move(op,where,unresolved)


def collect(game, *, inspect_commands=None):
    """Inventory only, never read save files, eval Ruby, or judge slots free."""
    game=preflight.checked_path(game,kind="directory")
    infos,maps,before=preflight.checked_inventory(game)
    if sum(path.stat().st_size for path in maps.values())>MAX_CORPUS:
        raise RemapBlocked("map_corpus_too_large","target")
    refs,count,opaque={},Counter(),{}
    def mark(kind,target,where):
        item=refs.setdefault(target, {"count":0,"examples":[]})
        item["count"]+=1
        count[kind]+=1
        if len(item["examples"])<4:
            item["examples"].append(where)
    def unresolved(reason,where):
        item=opaque.setdefault(reason,{"count":0,"samples":[]})
        item["count"]+=1
        if len(item["samples"])<4:
            item["samples"].append(where)
    def inspect(commands, where, record, opaque):
        part(commands,where,record,opaque)
        if inspect_commands is not None:
            inspect_commands(commands,where)
    for mid,info in infos.items():
        where=f"MapInfos/{mid}"
        prev=attributes(info,"RPG::MapInfo",where).get("@parent_id")
        if map_id(prev):
            mark("parent_map",prev,where)
        elif type(prev) is not int or prev!=0:
            unresolved("invalid_map_parent",where)
    for mid,path in sorted(maps.items()):
        where=f"Map{mid:03d}"
        fields=attributes(loads(preflight.checked_path(path,kind="file",maximum=preflight.MAX_MAP).read_bytes()),"RPG::Map",where)
        if not isinstance(fields.get("@events"),dict):
            raise RemapBlocked("malformed_map_events",where)
        for eid,evt in fields["@events"].items():
            if type(eid) is not int or eid<1:
                raise RemapBlocked("invalid_event_id",where)
            ident=f"{where}/event{eid}"
            pages=attributes(evt,"RPG::Event",ident).get("@pages")
            if not isinstance(pages,list):
                raise RemapBlocked("malformed_event_pages",ident)
            for i,page in enumerate(pages,1):
                label=f"{ident}/page{i}"
                obj=attributes(page,"RPG::Event::Page",label)
                if "@move_route" in obj:
                    moves(obj["@move_route"],label,unresolved)
                inspect(obj.get("@list"),label,mark,unresolved)
    # Parsed binary/PBS layers are still partial: scripts are never executed
    # and a baseline does not justify a decision about persistent save IDs.
    layers = native_layers(game,inspect,mark,unresolved)
    for group in ("runtime_scripts_plugins", "save_policy"):
        unresolved(group+"_unverified","target")
    _,after_paths,after=preflight.checked_inventory(game)
    if after!=before or after_paths.keys()!=maps.keys():
        raise RemapBlocked("map_inventory_changed","target")
    occupied=infos.keys() & maps.keys()
    return {"status":"PARTIAL_WINDOWS_REFERENCE_CENSUS","index_sha256":before,
            "indexed":len(infos),"physical":len(maps),"reference_counts":dict(count),
            "analyzed_layers":layers,
            "typed_targets":{k:refs[k] for k in sorted(refs)},
            "missing_targets":sorted(refs.keys()-occupied),"unresolved_refs":opaque,
            "reference_review_complete":False,"allocations":[],"writes":0,
            "can_install":False,"safe_to_merge":False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--game",type=Path,required=True,help="cópia descartável")
    args=p.parse_args()
    try:
        print(json.dumps(collect(args.game),indent=2))
    except (OSError,ValueError,TypeError,RecursionError) as error:
        p.exit(2,"Inventário indisponível: "+str(error)+"\n")
    # A partial report must never be mistaken for green allocation evidence.
    return 2


if __name__=="__main__":
    raise SystemExit(main())
