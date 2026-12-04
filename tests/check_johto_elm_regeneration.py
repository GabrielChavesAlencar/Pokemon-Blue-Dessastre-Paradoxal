"""Reproduce the project-authored lab geometry privately on Linux; never mount or publish."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from hashlib import sha256

from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_new_bark as opening
from qa.unified_campaign import johto_author_preview as preview
from server.ruby_marshal import loads

ROLE = "JOHTO_NEW_BARK_ELM_LAB"
EXPECTED_RECIPE = "5e2618daf3cdaf729ef1b6666cb4ee3d01c15fdf"


def pin(repo):
    return subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"], text=True).strip()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(sandbox):
    if os.name != "posix" or os.getenv("GITHUB_ACTIONS") != "true":
        raise ValueError("Requires isolated hosted Linux")
    root = sandbox.resolve(strict=True)
    if root.parent != Path(os.environ["RUNNER_TEMP"]).resolve() or sandbox.is_symlink():
        raise ValueError("Refusing any personal or existing non-runner copy")
    root_work = root/".blue-work"
    if root_work.exists() or (root/"game").is_symlink():
        raise ValueError("Source staging already occupied")
    root_work.mkdir()
    if pin(preview.PROJECT) != EXPECTED_RECIPE or pin(root/"game") != preview.BASE_REV:
        raise ValueError("Unexpected authored recipe or Decades revision")
    seven = shutil.which("7z") or shutil.which("7zz")
    if not seven:
        raise ValueError("This test needs 7-Zip")
    reader = lambda archive,members: geometry.sevenzip_reader(seven,archive,members)
    before = preview.ensure_base(root/"game")
    geometry.prepare(root_work,read=reader)
    preview.prepare_preview(root)
    out, source = opening.prepare(root,read=reader)
    if source["status"] != "AUTHORED_OPENING_STRUCTURAL_PREVIEW_NOT_PLAYABLE":
        raise ValueError("Generated output changed scope")
    index = json.loads((out/"johto-stage.json").read_text(encoding="utf-8"))
    row, = [row for row in index["maps"] if row.get("symbol") == ROLE]
    mid = row["destination_id"]
    if type(mid) is not int or not 600<=mid<=999 or row.get("source_id") is not None:
        raise ValueError("Lab scratch ID or owner changed")
    map_path = out/"Data"/f"Map{mid:03d}.rxdata"
    room = loads(map_path.read_bytes()).attrs
    events=[]
    for event in room["@events"].values():
        for page in event.attrs["@pages"]:
            events.append({"point":[event.attrs["@x"],event.attrs["@y"]],
                           "trigger":page.attrs["@trigger"],
                           "commands":[item.attrs["@code"] for item in page.attrs["@list"]]})
    if [room["@width"],room["@height"]] != [20,16] or events != [{"point":[9,12],"trigger":1,"commands":[201,0]}]:
        raise ValueError("Lab source has different geometry or gained runtime callbacks")
    digest_out = digest(map_path)
    graphic = digest(out/"Graphics/Tilesets/BLUE_JOHTO_ELM_INSIDE.png")
    if preview.ensure_base(root/"game") != before:
        raise ValueError("Base assets changed")
    project=Path(__file__).resolve().parents[1]
    sys.path.insert(0,str(project/"scripts/regions"))
    from johto_elm_qa_composition import compose, compose_town_candidate
    # QA consumes a separate town proposal, not the complete low-ID map
    # (whose other doors intentionally still point to temporary homes).
    town, = [entry for entry in index["maps"] if entry["symbol"]=="JOHTO_NEW_BARK_TOWN"]
    old_town=town["destination_id"]
    author_maps=[m for m in index["maps"] if m.get("source_id") is not None]
    author_paths=[out/"Data"/f"Map{a['destination_id']:03d}.rxdata" for a in author_maps]
    if len(author_paths)!=74 or len(set(author_paths))!=74:
        raise ValueError("Author exterior index no longer has 74 stable source identities")
    before_maps={p:digest(p) for p in author_paths}
    warps=json.loads((project/"data/regions/johto-stage07-warps.json").read_text(encoding="utf8"))
    story=json.loads((project/"data/regions/johto-stage08-story.json").read_text(encoding="utf8"))
    artifact=compose(lab=map_path.read_bytes(),town=(out/"Data"/f"Map{old_town:03d}.rxdata").read_bytes(),
                     art=(out/"Graphics/Tilesets/BLUE_JOHTO_ELM_INSIDE.png").read_bytes(),
                     old_lab=mid,old_town=old_town,warps=warps,story=story,
                     preserved_author_maps=len(author_paths))
    composed=artifact.pop("qa_room_only_bytes")
    if any(digest(p)!=h for p,h in before_maps.items()):
        raise ValueError("The module changed an authored Johto map")
    # Reproduce exact lab palette composition order (same ordered 74 source
    # records as JR05). New Bark's payload is isolated from the output index.
    sys.path.insert(0,str(preview.PROJECT/"qa/mapid_lab"))
    import geometry_compose
    ledger=json.loads((preview.PROJECT/"qa/mapid_lab/johto_lab_candidate.json").read_text())
    rows=ledger["maps"]
    if len(rows)!=74 or {a["id"] for a in rows}!=set(range(1000,1074)):
        raise ValueError("Unexpected high-ID author plan")
    source_root=root_work/geometry.REVISION
    mounted=root_work/"johto-mapid-abi-check"
    result=geometry_compose.compose(
        {"johto":source_root}, {"samples":[{"region":"johto","source_id":a["source_id"],"lab_id":a["id"]} for a in rows]},
        (root/"game/Data/MapInfos.rxdata").read_bytes(),(root/"game/Data/Tilesets.rxdata").read_bytes(),mounted)
    contents=result["contents"]
    candidate=compose_town_candidate(projected_1002=contents["Data/Map1002.rxdata"],
        original_79=(source_root/"Data/Map079.rxdata").read_bytes(),
        original_palette=loads((source_root/"Data/Tilesets.rxdata").read_bytes()),
        projected_palette=loads(contents["Data/Tilesets.rxdata"]),
        town_low=(out/"Data"/f"Map{old_town:03d}.rxdata").read_bytes(),old_lab=mid,lab_qa=composed,
        authored_sha256=next(a["sha256"] for a in rows if a["source_id"]==79))
    town_blob=candidate.pop("town_qa_bytes")
    if any((mounted/rel).read_bytes()!=data for rel,data in contents.items()):
        raise ValueError("QA comparison overwrote a source map candidate")
    artifact["paired_town_candidate"]=dict(candidate,sha256=sha256(town_blob).hexdigest())
    assets=root/"game"/"Graphics/Characters"
    artifact["ball_sprite_from_pinned_decades"]=digest(assets/"Object_Ball.png")
    elf=assets/"NPC_HGSS_Professor_Elm.png"
    if elf.is_file() and not elf.is_symlink() and elf.read_bytes().startswith(bytes.fromhex("89504e470d0a1a0a")):
        artifact["elm_sprite_from_pinned_decades"]=digest(elf)
    else:
        artifact["elm_sprite_from_pinned_decades"]=None
    from johto_elm_mapid_export import export_payload, BALL_SPRITE, ELM_SPRITE
    catalog=frozenset(row_id for row_id in loads(contents["Data/MapInfos.rxdata"]))
    existing={x.relative_to(root/"game").as_posix():x.read_bytes()
              for folder in ("Graphics/Characters","Graphics/Autotiles","Graphics/Panoramas",
                             "Graphics/Fogs","Graphics/Battlebacks")
              for x in (root/"game"/folder).glob("*.png") if x.is_file() and not x.is_symlink()}
    regen_args=dict(current_index=contents["Data/MapInfos.rxdata"],current_tilesets=contents["Data/Tilesets.rxdata"],
      current_1002=contents["Data/Map1002.rxdata"],current_map_ids=catalog,expected_current_count=281,
      source_79=(source_root/"Data/Map079.rxdata").read_bytes(),
      source_tilesets=(source_root/"Data/Tilesets.rxdata").read_bytes(),legacy_room=map_path.read_bytes(),
      legacy_town=(out/"Data"/f"Map{old_town:03d}.rxdata").read_bytes(),
      legacy_opening_tilesets=(out/"Data/Tilesets.rxdata").read_bytes(),legacy_room_id=mid,legacy_town_id=old_town,
      authored_lab_art=(out/"Graphics/Tilesets/BLUE_JOHTO_ELM_INSIDE.png").read_bytes(),
      decoded_story=story,decoded_warps=warps,authorized_sprites={k:existing[k] for k in (BALL_SPRITE,ELM_SPRITE)},
      existing_assets=existing)
    export=export_payload(**regen_args)
    if export["proof"]["after_index"]!=282 or "Graphics/Characters/Object_Ball.png" in export["files"]:
        raise ValueError("Export tried to duplicate native asset or miscounted output maps")
    # Never allow an occupied physical ID, even if it is not indexed.
    try:
        export_payload(**(regen_args | {"current_map_ids":catalog | {1074}}))
    except ValueError:
        pass
    else:
        raise AssertionError("Occupied 1074 was accepted")
    drift=existing | {"Graphics/Autotiles/water2.png":existing["Graphics/Autotiles/water2.png"]+b"changed"}
    try:
        export_payload(**(regen_args | {"existing_assets":drift}))
    except ValueError:
        pass
    else:
        raise AssertionError("Replaced native autotile provenance accepted")
    artifact["installer_export_qa"]=export["proof"]
    from johto_elm_spawn_candidate import prove_spawn
    home, = (r for r in index["maps"] if r["symbol"]=="JOHTO_NEW_BARK_PLAYER_HOME_1F")
    start=prove_spawn(authored_home_bytes=(out/"Data"/f"Map{home['destination_id']:03d}.rxdata").read_bytes(),
                      old_town_id=old_town,projected_town=regen_args["current_1002"],
                      projected_palette=regen_args["current_tilesets"],
                      patched_town=export["files"]["Data/Map1002.rxdata"])
    artifact["spawn_and_access_qa"]=start
    from johto_elm_mapid_prepare import prepare_elm_payload, map_inventory, write_new
    from johto_elm_mapid_export import INHERITED_ASSETS
    # Augment the geometry-only projection with the 207 existing stock
    # binary maps. Simulate installer stage's partial author extraction.
    for file in map_inventory(root/"game").values():
        write_new(mounted/"Data"/file.name,file.read_bytes())
    for rel in (BALL_SPRITE,ELM_SPRITE,*INHERITED_ASSETS):
        write_new(mounted/rel,(root/"game"/rel).read_bytes())
    partial=root/"runner-input"/geometry.ROOT
    for rel in geometry.reviewed():
        if rel.startswith("Data/"):
            write_new(partial/rel,(source_root/rel).read_bytes())
    area=root/"runner-adapter-scratch"
    area.mkdir()
    via=prepare_elm_payload(game_scratch=mounted,johto_extracted=partial,
      johto_archive=root_work/geometry.source.CACHE_NAME,decades_reference=root/"game",
      scratch_parent=area,sevenzip=Path(seven).resolve(),expected_count=281,recipe_project=preview.PROJECT)
    if via["files"]!=export["files"] or via["proof"]["file_sha256"]!=export["proof"]["file_sha256"]:
        raise ValueError("The runner adapter did not reproduce the exact export")
    if list(area.iterdir()) or via["proof"]["runner_adapter"]["missing_members_from_verified_local_archive"]<1:
        raise ValueError("Private output leaked or missing-member fall back was not tested")
    artifact["runner_adapter_without_boot"]=via["proof"]["runner_adapter"]
    print(json.dumps({"marker":"JOHTO_ELM_REGENERATED_AND_QA_COMPOSED",
          "recipe":EXPECTED_RECIPE,"decades_commit":preview.BASE_REV,"lab_role":ROLE,
          "temporary_id_not_reserved":mid,"room_sha256":digest_out,"lab_graphic_sha256":graphic,
          "extents":[20,16],"real_event_bytes":events,"playable":False,"composed_room_sha256":sha256(composed).hexdigest(),"composition":artifact,
          "active_actor_or_balls":0,"can_install":False},separators=(",",":")))


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--sandbox",type=Path,required=True)
    run(p.parse_args().sandbox)
