"""Installer integration input for Elm's QA staging, not an installer.

The call returns immutable bytes keyed by POSIX target paths. It never writes,
creates a runtime registration, edits a save, opens a game, or publishes assets.
Root owns raising the final integrated index from 990 to 991 and activating it.
"""
from __future__ import annotations

import copy
import re
from hashlib import sha256
from pathlib import Path

from build_johto_events import EVENT_CLASSES
from johto_elm_qa_composition import compose, compose_town_candidate
from server.ruby_marshal import RubyObject, loads, text
from stage import serialize

QA_ID = 1074
TOWN_ID = 1002
ORIGINAL_TOWN_SHA = "e5ffa3a8831101eca319b2567ebc3f6cff22ac673072776a31bf69fceaefc9c9"
ELM_SPRITE = "Graphics/Characters/NPC_HGSS_Professor_Elm.png"
BALL_SPRITE = "Graphics/Characters/Object_Ball.png"
LAB_GRAPHIC = "Graphics/Tilesets/BLUE_JOHTO_ELM_INSIDE.png"
NATIVE_ASSETS = {
    ELM_SPRITE: "f055fac3e45a48efd927f4f8729462d9b749b6c75e7e98fd1e0e4f491c5bfccb",
    BALL_SPRITE: "f2e1f57cb9422d37d777d2924e0d54f1cbb95247378036f7416e87b189252220",
}
INHERITED_ASSETS = {
    "Graphics/Autotiles/water2.png":"7f7e68392fe9aaaab445e7b38aff0bf34faebe6c0768a642e301b574d4017fbe",
    "Graphics/Autotiles/Waterfall2.png":"d945ada6447dd1a44534d766ff64841805d706b32909444d2d700bdb3e0cb3c9",
    "Graphics/Autotiles/Tall Grass.png":"a3612574ea8ae29491a67ef726283ab6f19673ffdbc074e018c61a02d44c4654",
}
ROOM_PRE_REBASE_SHA = "21fb4215bee1241f6983b3b6d73ec3ed67138ef12a735838ea98b833437aae9e"


def sha(raw):
    return sha256(raw).hexdigest()


def export_payload(*, current_index, current_tilesets, current_1002, current_map_ids, expected_current_count,
                   source_79, source_tilesets, legacy_room, legacy_town, legacy_opening_tilesets,
                   legacy_room_id, legacy_town_id, authored_lab_art, decoded_story, decoded_warps,
                   authorized_sprites, existing_assets, atlas_sources=None):
    """Return {"files": {relative_path: bytes}, "proof": {...}} from verified inputs.

    The caller supplies the real physical index/MapNNN listing and any installed
    sprite/palette assets; this pure module does not guess whether a path is free.
    Accepted counts are 281 for the isolated 207+74 QA stage and 990 for the
    existing delivered shape. The result is pending, not an authorization.
    """
    names = ("current_index","current_tilesets","current_1002","source_79","source_tilesets",
             "legacy_room","legacy_town","legacy_opening_tilesets","authored_lab_art")
    args = locals().copy()
    if not all(type(args[n]) is bytes and args[n] for n in names):
        raise ValueError("Every map and palette input must be exact binary bytes")
    if type(expected_current_count) is not int or expected_current_count not in (281,990):
        raise ValueError("Unknown stage; do not adjust the global map count silently")
    idx, palette, original, gen_palette = (loads(args[n]) for n in
                         ("current_index","current_tilesets","source_tilesets","legacy_opening_tilesets"))
    if (type(idx) is not dict or type(palette) is not list or type(original) is not list or
            type(gen_palette) is not list or not 1 <= len(palette) <= 65534):
        raise ValueError("Unexpected native index or palette type")
    if (type(current_map_ids) is not frozenset or any(type(n) is not int for n in current_map_ids)
            or set(idx) != current_map_ids or any(type(n) is not int for n in idx)
            or QA_ID in current_map_ids or len(idx)!=expected_current_count
            or set(range(1000,1074)) != {n for n in idx if 1000 <= n < 2000}):
        raise ValueError("Map1074 occupied or 74-map native Johto ownership differs")
    if not isinstance(idx[TOWN_ID],RubyObject) or idx[TOWN_ID].name!="RPG::MapInfo" or (
            text(idx[TOWN_ID].attrs["@name"])!="BlueLab_johto_New Bark Town"):
        raise ValueError("Projected New Bark identity is not the expected owner")
    if type(authorized_sprites) is not dict or set(authorized_sprites)!=set(NATIVE_ASSETS) or type(existing_assets) is not dict:
        raise ValueError("Missing verified source sprites or target asset inventory")
    for path, expected in NATIVE_ASSETS.items():
        raw=authorized_sprites[path]
        if type(raw) is not bytes or not raw.startswith(bytes.fromhex("89504e470d0a1a0a")) or sha(raw)!=expected:
            raise ValueError("Unverified official sprite bytes: "+path)
    inserted = compose(lab=legacy_room,town=legacy_town,art=authored_lab_art, old_lab=legacy_room_id,
        old_town=legacy_town_id,warps=decoded_warps,story=decoded_story,preserved_author_maps=74,atlas_sources=atlas_sources)
    room_old=inserted.pop("qa_room_only_bytes")
    if sha(room_old)!=ROOM_PRE_REBASE_SHA:
        raise ValueError("Previously successful static room proof no longer matches")
    paired=compose_town_candidate(projected_1002=current_1002,original_79=source_79,original_palette=original,
        projected_palette=palette,town_low=legacy_town,old_lab=legacy_room_id,lab_qa=room_old,
        authored_sha256=ORIGINAL_TOWN_SHA)
    town_new=paired.pop("town_qa_bytes")

    inside=loads(room_old)
    original_graph_id=inside.attrs["@tileset_id"]
    if (type(original_graph_id) is not int or not 1 <= original_graph_id < len(gen_palette) or
            not isinstance(gen_palette[original_graph_id],RubyObject) or
            gen_palette[original_graph_id].name != "RPG::Tileset"):
        raise ValueError("Regenerated Elm palette identity missing")
    elm_tiles=copy.deepcopy(gen_palette[original_graph_id])
    if text(elm_tiles.attrs["@tileset_name"])!="BLUE_JOHTO_ELM_INSIDE":
        raise ValueError("Not the dedicated authored Elm tileset")
    # Preserved stock palette references may be inherited from native Inside.
    # Check the authored Elm names/collision tables against that same fixed base
    # rather than guessing or emitting an unverified filename.
    native_names=[p for p in palette if isinstance(p,RubyObject) and p.name=="RPG::Tileset" and
                  text(p.attrs.get("@tileset_name",b""))=="Inside"]
    if (not native_names or not any(elm_tiles.attrs["@autotile_names"]==n.attrs["@autotile_names"]
                                  for n in native_names)):
        raise ValueError("Native Inside/autotile render dependencies are not present")
    inherited={}
    for alias in elm_tiles.attrs["@autotile_names"]:
        label=text(alias)
        if not label:
            continue
        if not re.fullmatch(r"[A-Za-z0-9 _()'-]{1,100}",label):
            raise ValueError("Invalid native Elm autotile dependency")
        path="Graphics/Autotiles/"+label+".png"
        value=existing_assets.get(path)
        if type(value) is not bytes or not value.startswith(bytes.fromhex("89504e470d0a1a0a")):
            raise ValueError("Required native Elm autotile is missing: "+path)
        inherited[path]=sha(value)
    for field,folder in (("@panorama_name","Panoramas"),("@fog_name","Fogs"),("@battleback_name","Battlebacks")):
        label=text(elm_tiles.attrs.get(field,b""))
        if not label:
            continue
        if not re.fullmatch(r"[A-Za-z0-9 _()'-]{1,100}",label):
            raise ValueError("Invalid native Elm palette dependency")
        path=f"Graphics/{folder}/{label}.png"
        value=existing_assets.get(path)
        if type(value) is not bytes or not value.startswith(bytes.fromhex("89504e470d0a1a0a")):
            raise ValueError("Required native Elm inherited palette asset is missing: "+path)
        inherited[path]=sha(value)
    if any(isinstance(p,RubyObject) and text(p.attrs.get("@tileset_name",b"")) == "BLUE_JOHTO_ELM_INSIDE" for p in palette):
        raise ValueError("Elm tileset already present before this insertion")
    if inherited != INHERITED_ASSETS:
        raise ValueError("Elm inherited native art differs from the independently verified Decades pins")
    new_tid=len(palette)
    elm_tiles.attrs["@id"]=new_tid
    inside.attrs["@tileset_id"]=new_tid
    new_room=serialize(inside,EVENT_CLASSES)
    new_pal=serialize([*palette,elm_tiles])
    info=copy.deepcopy(idx[TOWN_ID])
    info.attrs["@name"]=b"BlueLab_johto_Elm Laboratory"
    info.attrs["@parent_id"]=TOWN_ID
    new_idx=serialize(idx | {QA_ID:info})
    got_index, got_palette, got_room=(loads(v) for v in (new_idx,new_pal,new_room))
    if (len(got_index)!=expected_current_count+1 or
            {k:v for k,v in got_index.items() if k != QA_ID} != idx or
            got_index[QA_ID].attrs["@parent_id"]!=TOWN_ID or len(got_palette)!=len(palette)+1 or
            got_palette[:len(palette)]!=palette or got_palette[-1]!=elm_tiles or
            got_room.attrs["@tileset_id"]!=new_tid or
            {k:v for k,v in got_room.attrs.items() if k!="@tileset_id"} !=
            {k:v for k,v in loads(room_old).attrs.items() if k!="@tileset_id"}):
        raise ValueError("Roundtrip touched a prior palette, index record or authored event")

    files={"Data/Map1002.rxdata":town_new,"Data/Map1074.rxdata":new_room,
           "Data/MapInfos.rxdata":new_idx,"Data/Tilesets.rxdata":new_pal}
    reused={}
    for path, raw in {LAB_GRAPHIC:authored_lab_art,**authorized_sprites}.items():
        if path in existing_assets:
            if type(existing_assets[path]) is not bytes or existing_assets[path]!=raw:
                raise ValueError("Refusing to replace an unrelated/incompatible asset: "+path)
            reused[path]=sha(raw)
        else:
            files[path]=raw
    source=Path(__file__).resolve().parent
    callbacks={
        "Data/blue-mapid-johto-elm-prologue.rb": "JohtoElmMapIDPrologue.rb",
    }
    for rel,name in callbacks.items():
        if rel in existing_assets:
            raise ValueError("Existing passive companion file must not be overwritten")
        src=source/name
        if src.is_symlink() or not src.is_file():
            raise ValueError("Missing reviewed Ruby callback source: "+name)
        files[rel]=src.read_bytes()
    meta="PBS/map_metadata_johto_elm_prologue.txt"
    if meta in existing_assets:
        raise ValueError("Refusing to overwrite a previously compiled Elm PBS contract")
    files[meta]=b"[1074]\nName = Elm Laboratory\nOutdoor = false\nBicycle = false\n\n"
    proof={"scope":"ELM_QA_BINARY_PAYLOAD_UNINSTALLED","before_index":expected_current_count,
           "after_index":expected_current_count+1,"new_role":"JOHTO_NEW_BARK_ELM_LAB","proposed_mapid":QA_ID,
           "existing_johto_maps_preserved":74,"existing_1002_fields_unchanged_except_single_event":True,
           "existing_tilesets_preserved":len(palette),"new_tileset_id":new_tid,
           "actors":inserted["pending_actor_binding"],"return":paired["reciprocal_typed_transfers"],
           "existing_verified_assets_reused":reused,"inherited_native_assets":inherited,
           "passive_ruby_files":list(callbacks),"required_existing_johto_pilot":["regional_state","elm"],
           "compatible_pilot_recipe":"fd2fdfdfe2f2aa3585a569bfd19d88880a2c65d9",
           "activation_requires":["central stable-role approval","runtime loader and explicit actor registration",
                                  "native real New Game, Elm choices, and exit confirmation on correct map",
                                  "consistent 991 integrated gate and travel regression"],
           "root_should_call_finish_only_after_native_exit":True,"runtime_enabled":False,
           "input_hashes":{"Map1002":sha(current_1002),"MapInfos":sha(current_index),"Tilesets":sha(current_tilesets)},
           "file_sha256":{k:sha(v) for k,v in sorted(files.items())}}
    return {"files":files,"proof":proof}
