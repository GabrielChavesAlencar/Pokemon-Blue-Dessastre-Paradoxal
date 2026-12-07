"""JV03: match a repeated ship-interior trim motif using only pinned Olivine Marina source."""
from collections import Counter, defaultdict
from copy import deepcopy
from io import BytesIO
import argparse
import json
import os
from pathlib import Path
import shutil
import struct

from PIL import Image

from johto_jv02_slowpoke_well_floor import (
    ROOT, digest, fetch_exact_author_archive, geometry, loads, need, serialize,
    source, table_values, text,
)

AUTHORED_ID, REFERENCE_ID, SLOT = 94, 1016, 24
MAP = "Data/Map094.rxdata"
ATLAS = "Graphics/Tilesets/Johtoshiptile.png"
MAP_SHA = "09c3579d6747c51881b768d3a331c2d98ed26352d81e3ffd1e61f2e6304812e4"
ATLAS_SHA = "0acd882d2123ede427fbeb00122ffc511197f3f152752a953fc9af32f1dd2e1f"


def proof(cache):
    reviewed = geometry.reviewed()
    names = ("Data/MapInfos.rxdata", MAP, "Data/Tilesets.rxdata", ATLAS)
    members = {name: reviewed[name] for name in names}
    raw = geometry.sevenzip_reader(Path(shutil.which("7z")).resolve(strict=True),
                                  source.acquire(cache, fetch_exact_author_archive),
                                  [geometry.ROOT + "/" + name for name in names])
    parts = geometry.checked_stream(raw, members)
    need(digest(parts[MAP]) == MAP_SHA and digest(parts[ATLAS]) == ATLAS_SHA, "Olivine pins changed")
    registry = json.loads((ROOT / "qa/mapid_lab/johto_lab_candidate.json").read_text("utf8"))
    identity = [r for r in registry["maps"] if r["id"] == REFERENCE_ID]
    need(len(identity) == 1 and
         (identity[0]["source_id"], identity[0]["title"], identity[0]["tileset"],
          identity[0]["sha256"]) == (AUTHORED_ID, "Olivine Marina", SLOT, MAP_SHA),
         "Olivine reference changed")
    room, info, palettes = (loads(parts[name]) for name in (MAP, names[0], names[2]))
    need(room.name == "RPG::Map" and room.attrs["@tileset_id"] == SLOT and
         text(info[AUTHORED_ID].attrs["@name"]) == "Olivine Marina", "Olivine identity changed")
    pal = palettes[SLOT]
    need(pal.name == "RPG::Tileset" and pal.attrs["@id"] == SLOT and
         text(pal.attrs["@tileset_name"]) == "Johtoshiptile", "not the exact ship atlas")
    shape, cells = table_values(room.attrs["@data"].data, 3)
    w, h, depth = shape
    need(depth == 3 and min(w, h) >= 9, "unexpected map geometry")
    n = w * h
    events = room.attrs["@events"]
    positions = {(event.attrs["@x"], event.attrs["@y"]) for event in events.values()}
    need(len(positions) <= len(events) and all(0 <= x < w and 0 <= y < h for x,y in positions),
         "could not protect all original events")
    sig = tuple(zip(*(table_values(pal.attrs[k].data, 1)[1] for k in
                      ("@passages", "@priorities", "@terrain_tags")), strict=True))
    with Image.open(BytesIO(parts[ATLAS])) as img:
        need(img.format == "PNG" and img.width == 256 and 32 <= img.height <= 16000 and img.height % 32 == 0,
             "atlas geometry drift")
        atlas = img.convert("RGBA")
    swatches = {}
    for t, count in Counter(cells).items():
        if not (384 <= t < min(len(sig), 384 + (atlas.height // 32) * 8) and
                count >= 2 and sig[t][0] & 15 == 15 and sig[t][2] == 0):
            continue
        row, col = divmod(t - 384, 8)
        p = atlas.crop((col*32, row*32, col*32+32, row*32+32)).tobytes()
        if sum(bool(a) for a in p[3::4]) >= 512:
            swatches[t] = p
    around = ((-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1))
    matching = defaultdict(list)
    for z in range(3):
        for y in range(3, h-3):
            for x in range(3, w-3):
                q = y*w+x
                t = cells[z*n+q]
                if t not in swatches or any(cells[zz*n+q] for zz in range(z+1,3)):
                    continue
                adj = tuple(cells[z*n+(y+dy)*w+x+dx] for dx,dy in around)
                if len(set(adj)) < 3 or not any(adj[:4]):
                    continue
                base = tuple(cells[zz*n+q] for zz in range(z))
                matching[(z, base, adj)].append((t, x, y))
    choices = []
    for (z, base, adj), appearances in matching.items():
        by_tile = Counter(t for t, x, y in appearances)
        if len(by_tile) != 2:
            continue
        (new, repeats), (old, isolated) = by_tile.most_common()
        if repeats < 2 or isolated != 1 or sig[old] != sig[new]:
            continue
        _old, x, y = next(p for p in appearances if p[0] == old)
        if any(max(abs(x-ex), abs(y-ey)) <= 3 for ex, ey in positions):
            continue
        a, b = swatches[old], swatches[new]
        if a[3::4] != b[3::4]:
            continue
        errors = [sum(abs(a[k+j]-b[k+j]) for j in range(3)) for k in range(0,4096,4) if a[k+3]]
        diff = sum(bool(v) for v in errors)
        if diff < 48 or not 2 <= sum(errors)/(len(errors)*3) <= 30:
            continue
        choices.append((-repeats, abs(old-new), z, y, x, old, new, diff))
    output = dict(source_map=AUTHORED_ID, qa_reference=REFERENCE_ID, name="Olivine Marina",
                  original_map_sha256=MAP_SHA, atlas_sha256=ATLAS_SHA, size=[w,h], palette=SLOT,
                  original_events=len(events), candidate_count=len(choices), maps_registered=0,
                  files_exported=0, game_run=False, installer_changed=False)
    if not choices:
        return "NO_SAFE_REPEAT", dict(output, candidate_changes=0, repeated_contexts=len(matching),
                                      blocked_swatches=len(swatches))
    neg_repeats, _, z, y, x, old, new, diff = min(choices)
    i = z*n+y*w+x
    calculated = list(cells)
    calculated[i] = new
    edited = deepcopy(room)
    edited.attrs["@data"].data = (struct.pack("<5I", 3, w, h, depth, len(calculated)) +
                                  struct.pack(f"<{len(calculated)}H", *calculated))
    blob = serialize(edited)
    check = loads(blob)
    shape2, after = table_values(check.attrs["@data"].data, 3)
    need(shape2 == shape and [j for j,(a,b) in enumerate(zip(cells,after,strict=True)) if a != b] == [i] and
         all(sig[a] == sig[b] for a,b in zip(cells,after,strict=True)) and
         all(v == check.attrs[k] for k,v in room.attrs.items() if k != "@data") and digest(blob) != MAP_SHA,
         "changed a nonvisual attribute")
    return "VISUAL_SOURCE_OK", dict(output, from_tile=old, to_tile=new, same_behavior=list(sig[old]),
                                    layer=z, coordinate=[x,y], matching_authored_motifs=-neg_repeats,
                                    different_pixels=diff, events_changed=0, candidate_changes=1,
                                    candidate_sha256=digest(blob),
                                    swatch_comparison_sha256=digest(swatches[old]+swatches[new]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path, required=True)
    args = p.parse_args()
    cache = args.cache.resolve(strict=True)
    tmp = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
         os.getenv("RUNNER_OS") == "Linux" and os.getenv("GITHUB_REPOSITORY") ==
         "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF") == "refs/heads/qa/mapid-johto-jv03-olivine-marina-trim" and
         cache.is_relative_to(tmp) and cache != tmp and not any(cache.iterdir()),
         "requires the dedicated disposable hosted Linux cache")
    status, evidence = proof(cache)
    print("JOHTO_JV03_OLIVINE_MARINA_" + status + " " + json.dumps(evidence, sort_keys=True), flush=True)
