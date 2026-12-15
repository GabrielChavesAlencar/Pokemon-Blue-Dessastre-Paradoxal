"""Confirm the seam between the approved Kitakami Road and Mossui sheets.

Only extend surveyed dry approaches. The travel, community-center door,
Academy invitation and seam transfers stay closed in this fixture.
"""
import argparse
from collections import deque
import json
from pathlib import Path
import shutil
import struct

from compose_approved_opening_transfers import read_cells
from mount_approved_cabo_poco_path import RubyData, serialize
from mount_approved_gym_towns import crop
from mount_approved_kitakami_opening import SITES
from mount_approved_player_home import connected
from stage_approved_cove_descent import samples
from stage_approved_opening_art import child, require

ROAD, MOSSUI = 8064, 8063
OFFSET = (40, -11)  # town origin, expressed in road-sheet tile coordinates
PALETTE = {(146,150,154), (167,173,161), (129,138,144),
           (197,196,182), (178,173,160), (211,208,189)}
# Start, approach, deliberately blocked threshold, bounded survey and minimum pavement samples.
PLANS = {
    ROAD: ((27,59), (41,21), (41,20), (22,21,43,59), 16, 55),
    MOSSUI: ((1,30), (15,16), (1,31), (1,15,22,30), 18, 29),
}


def shortest(options, start, finish):
    prev = {start: None}
    require(start in options and finish in options, "An approved pavement anchor is missing")
    queue = deque([start])
    while queue and finish not in prev:
        x, y = q = queue.popleft()
        for step in ((x,y-1), (x+1,y), (x-1,y), (x,y+1)):
            if step in options and step not in prev:
                prev[step] = q
                queue.append(step)
    require(finish in prev, "No dry route joins this pair of approved anchors")
    track = []
    while finish is not None:
        track.append(finish)
        finish = prev[finish]
    return list(reversed(track))


def stage(base, archive, out):
    base, archive = (p.resolve(strict=True) for p in (base, archive))
    require(not out.exists() and not out.resolve().is_relative_to(base), "Use fresh QA output")
    q = json.loads(child(base, "kitakami-opening-terrain-receipt.json").read_bytes())
    require(q["portals"] == 0 and not q["campaign_installed"], "Earlier QA terrain must stay sealed")
    idx = json.loads(child(archive, "index.json").read_bytes())["maps"]
    images = {}
    for mid, _, _, path, _ in SITES:
        if mid in PLANS:
            art, meta = crop(archive, idx, path)
            require(any(row["mapid"] == mid and row["sha256"] == meta["sha256"] for row in q["maps"]),
                    "Terrain and original approved sheets differ")
            images[mid] = art.convert("RGB")
    rd, town = images[ROAD], images[MOSSUI]
    dx, dy = (32*v for v in OFFSET)
    points = [(x,y) for x in range(7,town.width,37) for y in range(15,town.height,45)
              if 0 <= y+dy < rd.height and 0 <= x+dx < rd.width]
    rate = sum(rd.getpixel((x+dx,y+dy)) == town.getpixel((x,y)) for x,y in points)
    require(len(points) >= 300 and rate / len(points) >= .97, "The town is not the approved road inset")
    rows = {}
    shutil.copytree(base, out)
    for mid, (start, finish, seam, (l,t,r,b), limit, count) in PLANS.items():
        rel = f"Data/Map{mid}.rxdata"
        raw = child(base, rel).read_bytes()
        m, (w,h), cells = read_cells(raw)
        require(not m.attrs["@events"] and not m.attrs["@encounter_list"], "Unexpected entry already exists")
        old = {(i%w,i//w) for i,v in enumerate(cells[:w*h]) if v == 385}
        art = images[mid]
        options = {(x,y) for y in range(t,b+1) for x in range(l,r+1)
                   if sum(p in PALETTE for p in samples(art, (x,y))) >= limit}
        track = shortest(options, start, finish)
        require(len(track) == count and seam not in (old|set(track)) and
                sum(p in PALETTE for p in samples(art,seam)) >= 30,
                "A planned seam or its painted pavement shifted")
        for x,y in set(track)-old:
            i = x+y*w
            require(cells[i] == 384 and cells[i+w*h] == cells[i+2*w*h] == 0, "An earlier plane would change")
            cells[i] = 385
        require(old <= connected(old|set(track),start), "The former survey is no longer connected")
        m.attrs["@data"] = RubyData("Table", struct.pack("<5I",3,w,h,3,len(cells))+
                                    struct.pack(f"<{len(cells)}H", *cells))
        raw = serialize(m)
        reread, shape, checked = read_cells(raw)
        require(reread == m and shape == (w,h) and checked == cells, "Compiled walk differs")
        (out/rel).write_bytes(raw)
        rows[mid] = {"stance": track[-1] if mid == ROAD else track[0], "closed_threshold": seam,
                     "walk_cells": len(track), "new_cells": len(set(track)-old)}
    edited = {f"Map{mid}.rxdata" for mid in PLANS}
    require(all(p.read_bytes() == (out/"Data"/p.name).read_bytes()
                for p in (base/"Data").iterdir() if p.name not in edited), "Unrelated data changed")
    (out/"kitakami-road-survey.json").write_text(json.dumps({
        "alignment_tiles": OFFSET, "matching_pixels_sampled": rate, "total_pixels_sampled": len(points),
        "roads": rows, "transfers": 0, "campaign_installed": False, "engine_tested": False,
    }, indent=2)+"\n", encoding="utf-8")
    print("PALDEA_APPROVED_KITAKAMI_MOSSUI_STATIC_OK", rate, len(points),
          rows[ROAD]["walk_cells"], rows[MOSSUI]["walk_cells"], "no_portal")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("base", "archive", "out"):
        p.add_argument("--"+n, required=True, type=Path)
    a = p.parse_args()
    stage(a.base, a.archive, a.out)
