"""Detached, verified Johto field music candidate for the MapID build.

This module has no dispatch from the installer. Staging is recipe-scratch
only; audio is either already in pinned Decades or acquired directly from
the loop pack's author HTTPS origin. No assets are copied to GitHub.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import HTTPRedirectHandler, Request, build_opener

from scripts.mapid_windows.deployment import all_parents, need
from server.ruby_marshal import loads, text

ROOT = Path(__file__).resolve().parents[2]
SOURCE = "https://www.enls.eu/prelooped/downloads/HGSS/"
SOURCE_CREDIT = "ENLS's Pre-Looped Music Library: https://www.enls.eu/prelooped/"
SOURCE_COMPOSITION = "Original HeartGold / SoulSilver music: Pokémon / Nintendo / Game Freak / Creatures."
DECADES_REV = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
DECADES_CREDIT = "Existing Decades game input: https://github.com/HazyCrazy/Pokemon-Decades/tree/" + DECADES_REV
ROUTE38 = "HGSS 166 Route 38"
# filename stem -> (bytes, sha256, ENLS direct source versus existing Decades file)
TRACKS = {
    "HGSS 104 New Bark Town": (4_365_447, "e3e353226501cb896b804f5046c7226bbdb8dab3cba5f99ddcadcbd7f668fca9", True),
    "HGSS 107 Elms Lab": (3_258_931, "42dd5c3707d0e98de47b3e36b54ea14444115fc545f4b67ae58665a3513b4ed6", True),
    "HGSS 109 Route 29": (4_200_917, "0e7095ba3cad0640bbdddc0ae816477c1513c7b9add3903822b0849922593dc0", True),
    "HGSS 113 Cherrygrove City": (4_313_876, "020989b00831c3519353e9f9b62c354c8e82a12484d4d955d6d5b8e47305cbaf", True),
    ROUTE38: (774_849, "d01a65ea791f11d4bc21bdf274bdc678da82fa9357970fd8a92c48986528ff9d", False),
}
# Real authored map -> (low source numeric ID, exact index title, earlier Blue cue).
# No authored source number for the separately verified Elm Lab addition.
MAPS = {
    1002: (79, "New Bark Town", "HGSS 104 New Bark Town"),
    1003: (80, "Cherrygrove City", "HGSS 113 Cherrygrove City"),
    1026: (104, "Route 29", "HGSS 109 Route 29"),
    1039: (118, "Route 38", ROUTE38),
    1040: (119, "Route 39", ROUTE38),
    1074: (None, "Elm Laboratory", "HGSS 107 Elms Lab"),
}
CREDITS = "Data/blue-mapid-johto-field-audio-credits.txt"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def matches(raw, row):
    size, checksum, _ = row
    return len(raw) == size and raw[:4] == b"OggS" and sha256(raw).hexdigest() == checksum


def retrieve(name, row):
    size, _, remote = row
    if not remote:
        return None
    endpoint = SOURCE + quote(name + ".ogg", safe="")
    try:
        req = Request(endpoint, headers={"User-Agent": "Blue-MapID-Lab"})
        with build_opener(NoRedirect).open(req, timeout=20) as stream:
            if stream.status != 200 or stream.geturl() != endpoint:
                return None
            raw = stream.read(size + 1)
    except (TimeoutError, OSError, URLError):
        return None
    return raw if matches(raw, row) else None


def acquire(game, name, row):
    path = all_parents(game / "Audio" / "BGM" / (name + ".ogg"))
    if path.exists():
        # Preserve existing bytes even if unverifiable; not a repair utility.
        return path.is_file() and path.stat().st_size == row[0] and matches(path.read_bytes(), row)
    raw = retrieve(name, row)
    if raw is None:
        return False
    with path.open("xb") as out:
        out.write(raw)
    return True


def eligible(mid, catalog, index, world):
    source_id, title, _ = MAPS[mid]
    item = index.get(mid)
    need(item and item.name == "RPG::MapInfo" and text(item.attrs.get("@name")) == "BlueLab_johto_" + title,
         "staged Johto audio map ownership changed")
    rows = [row for row in catalog["maps"] if row["id"] == mid or
            source_id is not None and row["source_id"] == source_id]
    if source_id is None:
        need(not rows and item.attrs.get("@parent_id") == 1002, "wrong Elm Laboratory identity")
    else:
        need(len(rows) == 1 and (rows[0]["source_id"], rows[0]["id"], rows[0]["title"]) ==
             (source_id, mid, title), "Johto source projection differs")
    need(world.name == "RPG::Map", "not a Johto terrain")
    cue = world.attrs.get("@bgm")
    return (world.attrs.get("@autoplay_bgm") is False and cue and
            cue.name == "RPG::AudioFile" and not text(cue.attrs.get("@name")))


def stage(game, scratch):
    """Return map_id -> (exact BGM basename, volume); caller owns runtime wiring."""
    game, scratch = (all_parents(Path(p)).resolve(strict=True) for p in (game, scratch))
    need(game == ROOT / ".blue-work/kanto-mapid-reindexed-182" and
         scratch == ROOT.parent / "scratch" and ROOT.parent.name.startswith("recipe-"),
         "Johto audio staging must stay in the isolated Windows recipe")
    catalog = json.loads((ROOT / "qa/mapid_lab/johto_lab_candidate.json").read_text(encoding="utf-8"))
    index = loads(all_parents(game / "Data/MapInfos.rxdata").read_bytes())
    planned = {mid: row[2] for mid, row in MAPS.items()
               if eligible(mid, catalog, index, loads(all_parents(game / f"Data/Map{mid:03d}.rxdata").read_bytes()))}
    cues = sorted(set(planned.values()))
    with ThreadPoolExecutor(max_workers=4) as pool:
        present = {name for name, ready in zip(cues, pool.map(lambda name: acquire(game, name, TRACKS[name]), cues))
                   if ready}
    bindings = {mid: name for mid, name in planned.items() if name in present}
    if bindings:
        credits = [SOURCE_COMPOSITION]
        if any(TRACKS[name][2] for name in present):
            credits.append(SOURCE_CREDIT)
        if ROUTE38 in present:
            credits.append(DECADES_CREDIT)
        credits += [f"{mid}: {name}" for mid, name in sorted(bindings.items())]
        credit_file = all_parents(game / CREDITS)
        with credit_file.open("xb") as out:
            out.write(("\n".join(credits) + "\n").encode("utf-8"))
    print("MAPID_JOHTO_VERIFIED_FIELD_BGM_STAGED",
          f"maps={len(bindings)}/75 tracks={len(present)}/{len(cues)} "
          f"new_bark={int(1002 in bindings)} elm={int(1074 in bindings)} "
          f"route29={int(1026 in bindings)} cherrygrove={int(1003 in bindings)}",
          flush=True)
    return {mid: (name, 85) for mid, name in bindings.items()}
