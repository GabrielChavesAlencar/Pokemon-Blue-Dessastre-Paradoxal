"""Reproduce the project-authored lab geometry privately on Linux; never mount or publish."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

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
    print(json.dumps({"marker":"JOHTO_ELM_REGENERATED_STAGING_ONLY",
          "recipe":EXPECTED_RECIPE,"decades_commit":preview.BASE_REV,"lab_role":ROLE,
          "temporary_id_not_reserved":mid,"room_sha256":digest_out,"lab_graphic_sha256":graphic,
          "extents":[20,16],"real_event_bytes":events,"playable":False,
          "active_actor_or_balls":0,"can_install":False},separators=(",",":")))


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--sandbox",type=Path,required=True)
    run(p.parse_args().sandbox)
