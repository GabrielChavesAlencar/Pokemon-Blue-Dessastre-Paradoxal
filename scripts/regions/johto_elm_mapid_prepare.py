"""Read-only runner adapter from a mounted MapID scratch and exact source inputs.

No game file is changed and no game or external network process is called.
The Windows installer owner receives a proposal, not an activation.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import tempfile

from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_author_source as source
from johto_elm_mapid_export import (
    BALL_SPRITE, ELM_SPRITE, INHERITED_ASSETS, LAB_GRAPHIC, export_payload,
)
from johto_elm_spawn_candidate import prove_spawn

MAP = re.compile(r"Map([0-9]+)\.rxdata", re.IGNORECASE)
TOWN = "JOHTO_NEW_BARK_TOWN"
LAB = "JOHTO_NEW_BARK_ELM_LAB"
HOME = "JOHTO_NEW_BARK_PLAYER_HOME_1F"


def path_plain(p: Path) -> Path:
    if not isinstance(p, Path) or not p.is_absolute():
        raise ValueError("Use absolute scratch and source paths")
    p = p.absolute()
    for q in (p,*p.parents):
        st=q.lstat()
        if (q.is_symlink() or stat.S_ISLNK(st.st_mode) or
                getattr(st,"st_file_attributes",0)&0x400 or getattr(os.path,"isjunction",lambda _:False)(q)):
            raise ValueError("Refusing redirected source path")
    if p.resolve(strict=True)!=p:
        raise ValueError("Path did not resolve to the same object")
    return p


def read(p: Path, *, limit=16_000_000):
    p=path_plain(p)
    st=p.stat()
    if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or not 0<st.st_size<=limit:
        raise ValueError("Missing, linked, oversized or empty source file: "+p.name)
    return p.read_bytes()


def write_new(dest: Path, raw: bytes):
    dest.parent.mkdir(parents=True,exist_ok=True)
    with dest.open("xb") as h:
        h.write(raw)


def map_inventory(game: Path) -> dict[int,Path]:
    data=path_plain(game/"Data")
    out={}
    for p in data.iterdir():
        match=MAP.fullmatch(p.name)
        if not match:
            continue
        mid=int(match[1])
        if not mid or p.name!=f"Map{mid:03d}.rxdata" or mid in out or not path_plain(p).is_file():
            raise ValueError("Non-canonical physical MapID or duplicate: "+p.name)
        out[mid]=p
    return out


def prepare_elm_payload(*, game_scratch: Path, johto_extracted: Path,
                        johto_archive: Path, decades_reference: Path, scratch_parent: Path,
                        sevenzip: Path, expected_count: int=990, recipe_project: Path | None=None) -> dict:
    """Derive exactly the arguments for export on a 990-map assembled game.

    The old official archive is already available from stage_checkout. Incomplete
    extracted data is completed selectively in private scratch from that verified
    archive; no dependency fetch, no save I/O and no file/palette mutation outside scratch.
    `expected_count=281` is reserved for the isolated proof harness.
    """
    game, src, dex, area, seven, project=(path_plain(p) for p in
        (game_scratch,johto_extracted,decades_reference,scratch_parent,sevenzip,
         recipe_project or preview.PROJECT))
    if (expected_count not in (281,990) or type(expected_count) is not int or game==dex or
        any(not p.is_dir() for p in (game,src,dex,area,project)) or not seven.is_file() or
        any(area==p or area.is_relative_to(p) for p in (game,src,dex))):
        raise ValueError("Expected a distinct owned staging area and read-only source trees")
    if src.name not in (geometry.ROOT,geometry.REVISION):
        raise ValueError("Source must be the author's extracted root or its reviewed staging mirror")
    author=read(johto_archive,limit=8_330_075)
    if len(author)!=8_330_075 or sha256(author).hexdigest()!=source.SHA256:
        raise ValueError("Authorized Johto archive is not the reviewed cache file")
    before_base=preview.ensure_base(dex)
    opening.check_base(dex)
    game_ids=map_inventory(game)
    index=read(game/"Data/MapInfos.rxdata")
    tiles=read(game/"Data/Tilesets.rxdata")
    if len(game_ids)!=expected_count or 1002 not in game_ids or 1074 in game_ids:
        raise ValueError("The input is not the untouched base shape; 1074 must be unoccupied")
    live_town=read(game_ids[1002])
    existing={}
    for rel in (ELM_SPRITE,BALL_SPRITE,LAB_GRAPHIC,*INHERITED_ASSETS,
                "Data/blue-mapid-johto-elm-prologue.rb","PBS/map_metadata_johto_elm_prologue.txt"):
        if os.path.lexists(game/rel):
            existing[rel]=read(game/rel)
    allowed_sprites={p:read(dex/p) for p in (ELM_SPRITE,BALL_SPRITE)}
    # The geometry helper needs archive bytes/PBS in the private .blue-work
    # tree and copies only the manifest-known 90 assets/exterior/index files.
    with tempfile.TemporaryDirectory(prefix="e-",dir=area) as scratch:
        root=Path(scratch)
        g=root/"game"
        work=root/".blue-work"
        warchive=work/source.CACHE_NAME
        write_new(warchive,author)
        members=geometry.reviewed()
        from_source={}
        missing=[]
        for rel,(size,digest) in sorted(members.items()):
            candidate=src/rel
            if not os.path.lexists(candidate):
                missing.append(rel)
                continue
            raw=read(candidate,limit=2_000_000)
            if len(raw)!=size or sha256(raw).hexdigest()!=digest:
                raise ValueError("Extracted author source changed: "+rel)
            from_source[rel]=raw
        read_archive=lambda archive,members:geometry.sevenzip_reader(seven,archive,members)
        if missing:
            rest={k:members[k] for k in missing}
            data=read_archive(warchive,[geometry.ROOT+"/"+p for p in rest])
            from_source.update(geometry.checked_stream(data,rest))
        if set(from_source)!=set(members):
            raise ValueError("Incomplete authorized Johto source")
        for rel,raw in from_source.items():
            write_new(work/geometry.REVISION/rel,raw)
        for p in map_inventory(dex).values():
            write_new(g/"Data"/p.name,read(p,limit=2_000_000))
        for rel in ("Data/MapInfos.rxdata","Data/Tilesets.rxdata",*opening.ASSETS):
            write_new(g/rel,read(dex/rel,limit=2_000_000))
        preview.prepare_preview(root,project=project,compact_paths=True)
        out,receipt=opening.prepare(root,project=project,read=read_archive,compact_paths=True)
        if receipt["status"]!="AUTHORED_OPENING_STRUCTURAL_PREVIEW_NOT_PLAYABLE":
            raise ValueError("Unexpected regenerated geometry scope")
        staged=json.loads(read(out/"johto-stage.json"))
        ids={r["symbol"]:r["destination_id"] for r in staged["maps"]}
        for key in (TOWN,LAB,HOME):
            if key not in ids:
                raise ValueError("Missing generated proof role "+key)
        rel=lambda key:out/"Data"/f"Map{ids[key]:03d}.rxdata"
        plan=export_payload(current_index=index,current_tilesets=tiles,current_1002=live_town,
            current_map_ids=frozenset(game_ids),expected_current_count=expected_count,
            source_79=from_source["Data/Map079.rxdata"],source_tilesets=from_source["Data/Tilesets.rxdata"],
            legacy_room=read(rel(LAB)),legacy_town=read(rel(TOWN)),legacy_opening_tilesets=read(out/"Data/Tilesets.rxdata"),
            legacy_room_id=ids[LAB],legacy_town_id=ids[TOWN],authored_lab_art=read(out/LAB_GRAPHIC),
            decoded_story=json.loads(read(project/"data/regions/johto-stage08-story.json")),
            decoded_warps=json.loads(read(project/"data/regions/johto-stage07-warps.json")),
            authorized_sprites=allowed_sprites,existing_assets=existing,
            atlas_sources=(read(dex/"Graphics/Tilesets/Inside.png",limit=2_000_000),
                           allowed_sprites[BALL_SPRITE]))
        proof=prove_spawn(authored_home_bytes=read(rel(HOME)),old_town_id=ids[TOWN],
            projected_town=live_town,projected_palette=tiles,patched_town=plan["files"]["Data/Map1002.rxdata"])
        if proof["proved_adapted_candidate"] != [1002,13,34,2]:
            raise ValueError("The author's outdoor start has no safe static path to the lab")
        plan["proof"]["runner_adapter"]={
            "copied_from_verified_extracted":len(members)-len(missing),
            "missing_members_from_verified_local_archive":len(missing),
            "writes_to_native_game":0,"external_network":False,"runner_booted_game":False,
            "adapted_spawn":proof["proved_adapted_candidate"],
            "static_steps_to_door":proof["ply_to_lab_threshold"],
            "static_steps_back":proof["ply_from_town_return"],
        }
    if (read(game/"Data/MapInfos.rxdata")!=index or read(game/"Data/Tilesets.rxdata")!=tiles or
            read(game_ids[1002])!=live_town or map_inventory(game)!=game_ids or preview.ensure_base(dex)!=before_base):
        raise ValueError("Input drift occurred; do not use the output")
    return plan
