"""Mount the existing Violet Gym approach only in the exact disposable Johto overlay."""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import struct
import sys

from johto_jv05_violet_gym_approach_floor import (
    ROOT,PATCH,W,H,D,N,proof as validated_render,require,table_values,
)
from johto_jv01_elm_composed_floor import fetch_exact_author_archive
from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_author_preview as preview
from qa.unified_campaign import johto_native_overlay as overlay
from qa.unified_campaign import johto_violet_gym as gym
from server.ruby_marshal import loads,text

CANDIDATE = "f6ffe9c5ce8871bc4a6fb5a11957bfb6e4aff7aa10f24497ada951f9b62a44fd"
BASE_GRID = "02622da3133018348bd2afe95bcf98986b3a4b9c5cf68833cf5e0dae0218f727"


def sha(blob):
    return sha256(blob).hexdigest()


def files(root):
    return {p.relative_to(root).as_posix():sha(p.read_bytes())
            for p in root.rglob("*") if p.is_file() and
            p.relative_to(root).parts[0] != ".git"}


def propose(game, payload, old, scenario):
    g = scenario["gym"]
    gym_id = g["inside"][0]
    target = f"Data/Map{gym_id:03d}.rxdata"
    require(800 <= gym_id <= 999 and old[target] is None and not (game/target).exists() and
            g["inside"][1:] == list(gym.WAYPOINT) and len(g["doors"])==2,
            "Gym requires the existing composer-assigned scratch-only slot and pair of doors")
    native_info = loads(overlay.read(game,overlay.INFOS))
    claims = overlay.native_claims(game,native_info)
    require(gym_id not in claims and gym_id not in native_info and scenario["runtime_ids_only"] is True,
            "proposed gym ID is already owned or not marked scratch-only")
    before = loads(payload[target])
    native = loads(overlay.read(game,overlay.TILES))
    tiles = loads(payload[overlay.TILES])
    palette = tiles[before.attrs["@tileset_id"]]
    require(text(palette.attrs["@tileset_name"])=="Inside" and
            len([n for n in native if n and text(n.attrs.get("@tileset_name"))=="Inside"])==1,
            "composer does not use the authored Inside palette")
    original_palette = next(n for n in native if n and text(n.attrs.get("@tileset_name"))=="Inside")
    related = ("@passages","@priorities","@terrain_tags")
    native_sig, projected_sig = (tuple(zip(*(table_values(p.attrs[k].data,dimension=1)[1] for k in related),
                                           strict=True)) for p in (original_palette,palette))
    width,height,depth = shape = (W,H,D)
    table = before.attrs["@data"]
    room_info = loads(payload[overlay.INFOS])[gym_id]
    require((before.attrs["@width"],before.attrs["@height"])==(width,height) and
            sha(table.data)==BASE_GRID and text(room_info.attrs["@name"])=="Violet Gym - QA",
            "composer did not reproduce the real previously reviewed Stage11 baseline")
    require(room_info.attrs["@parent_id"]==scenario["map_ids"][overlay.violet.VIOLET],
            "authored scratch Gym is not attached to its real scratch Violet City")
    raw_shape,cells = table_values(table.data,dimension=3)
    require(raw_shape==shape,"unexpected room shape")
    events = before.attrs["@events"]
    positions = {(e.attrs["@x"],e.attrs["@y"]):text(e.attrs["@name"]) for e in events.values()}
    require(positions=={gym.LEADER:"JH_FALKNER_NATIVE_ACTION_QA",gym.EXIT:"JH_GYM_RETURN_VIOLET_QA"}
            and not ({gym.ENTRY,gym.WAYPOINT}|positions.keys()) & PATCH.keys(),
            "the composed Falkner or door event structure differs")
    changed=deepcopy(before)
    grid=list(cells)
    for (x,y),n in PATCH.items():
        i=y*W+x
        require(grid[i] in (1088,1089) and grid[i+N]==grid[i+2*N]==0 and
                native_sig[grid[i]]==projected_sig[grid[i]]==native_sig[n]==projected_sig[n]==(0,0,0),
                "source/projected travel signatures differ")
        grid[i]=n
    raw=struct.pack("<5I",3,*shape,len(grid))+struct.pack(f"<{len(grid)}H",*grid)
    require(sha(raw)==CANDIDATE and
            all(projected_sig[a]==projected_sig[b] for a,b in zip(cells,grid,strict=True)),
            "composed Gym no longer yields the exact verified appearance delta")
    changed.attrs["@data"].data=raw
    classes,_,_,_,serialize,_ = opening.gate.tools(ROOT)
    blob=serialize(changed,classes)
    after=loads(blob)
    start_walk,start_connected=gym.stage11(ROOT)[1](before,tiles)
    end_walk,end_connected=gym.stage11(ROOT)[1](after,tiles)
    points=(gym.ENTRY,gym.WAYPOINT,gym.LEADER,gym.EXIT)
    require(all(v==after.attrs[k] for k,v in before.attrs.items() if k!="@data") and
            all(start_walk(x,y)==end_walk(x,y) for x in range(W) for y in range(H)) and
            start_connected(points)==end_connected(points)==g["static_reachable_tiles"]==231,
            "the mounted visual change modified an original event or passage")
    return target,gym_id,blob,claims


def main(root):
    root=root.resolve(strict=True)
    tmp=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    require(os.getenv("GITHUB_ACTIONS")=="true" and os.getenv("RUNNER_ENVIRONMENT")=="github-hosted" and
            os.getenv("RUNNER_OS")=="Linux" and os.getenv("GITHUB_REPOSITORY")==
            "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
            os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-johto-jv06-violet-gym-scratch" and
            root.is_relative_to(tmp) and root.name.startswith("blue-johto-native-"),
            "only this disposable Linux runner scratch is permitted")
    game=root/"game"
    before=files(game)
    opening.check_base(game)
    visual=validated_render(game)
    require(visual["candidate_tile_grid_sha256"]==CANDIDATE,"reviewed rendering changed")
    seven=Path(shutil.which("7z")).resolve(strict=True)
    read=lambda archive,members:geometry.sevenzip_reader(seven,archive,members)
    geometry.prepare(root/".blue-work",read=read,fetch=fetch_exact_author_archive)
    preview.prepare_preview(root,project=ROOT,compact_paths=True)
    stage,receipt=opening.prepare(root,project=ROOT,read=read,compact_paths=True)
    require(receipt["can_install"] is False,"not a disposable preview")
    connections=opening.canonical_pbs(root,ROOT,read=read)
    print("JOHTO_JV06_EXACT_OPENING_STAGE_OK",flush=True)
    plain,old,scenario=overlay.build(game,stage,connections,project=ROOT)
    name,num,room,claimed=propose(game,plain,old,scenario)
    mounted={**plain,name:room}
    require({p for p in plain if plain[p]!=mounted[p]}=={name} and mounted.keys()==plain.keys(),
            "candidate replaces anything other than the composer-generated Gym")
    target=root/"native-game"
    shutil.copytree(game,target,ignore=shutil.ignore_patterns(".git"))
    overlay.apply_to_copy(game,target,mounted,old)
    got=files(target)
    require(set(got)==before.keys()|mounted.keys() and
            all(got[p]==sha(blob) for p,blob in mounted.items()) and
            all(before[p]==got[p] for p in before.keys()-mounted.keys()) and
            before==files(game),"mount changed stock source files or wrote outside approved scratch overlay")
    stock_maps=[p for p in before if overlay.FILE.fullmatch(Path(p).name)]
    require(len(stock_maps)==207 and not set(stock_maps)&mounted.keys(),"a real source map received an overwrite")
    require(num in loads(overlay.read(target,overlay.INFOS)) and num not in claimed,
            "scratch Gym index or map allocation deviates from original candidate")
    print("JOHTO_JV06_VIOLET_GYM_EXACT_SCRATCH_MOUNT_OK "+json.dumps({
        "scratch_gym_id":num,"exact_authored_gym_delta_cells":len(PATCH),
        "variant_payload_delta_paths":[name],"original_stock_maps_preserved":len(stock_maps),
        "events_preserved":2,"reciprocal_doors_preserved":2,"reachable_cells":231,
        "old_gym_sha256":sha(plain[name]),"new_gym_sha256":sha(room),
        "render_sha256":visual["side_by_side_render_sha256"],"source_files_unchanged":True,
        "installed_maps_written":0,"engine_run":False,"installer_changed":False,
        "artifacts_published":False},sort_keys=True),flush=True)


if __name__=="__main__":
    main(Path(sys.argv[1]))
