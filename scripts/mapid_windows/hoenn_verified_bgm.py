import os
"""Restore exact Hoenn author map BGM in the portable build, not the donor maps."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
from urllib.error import URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from scripts.mapid_windows.deployment import all_parents, need, plain
from server.ruby_marshal import loads, text

SOURCE_TRACK = re.compile(r"Audio/BGM/[A-Za-z0-9 .()_'&+-]+\.ogg\Z")
LITTLEROOT = "Audio/BGM/ORAS City - Littleroot (Littleroot Town).ogg"
LITTLEROOT_SHA256 = "ba73ae5d1a5506020daab4153cc3e8f35492f7fc787f0f5e9bbdd4d803159305"
LITTLEROOT_BLOB = "e611773dc11e2df94f6f1783e3d609de53febc14"
R101 = "Audio/BGM/ORAS Route 101 (Route 101).ogg"
OWNER = "Plugins/ZZZZ Blue Story and Presentation/RegionStart.rb"


def valid_blob(raw, row, *, ogg=False):
    return (len(raw) == row["size"] and
            sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest() == row["sha"] and
            (not ogg or raw.startswith(b"OggS")))


def track_for(world, ledger):
    if world.name != "RPG::Map" or world.attrs.get("@autoplay_bgm") is not True:
        return None
    bgm = world.attrs.get("@bgm")
    if not bgm or bgm.name != "RPG::AudioFile":
        return None
    attrs = bgm.attrs
    track = text(attrs.get("@name", b""))
    if not track:
        return None
    rel = f"Audio/BGM/{track}.ogg"
    if not SOURCE_TRACK.fullmatch(rel) or rel not in ledger:
        return None
    volume, pitch = attrs.get("@volume"), attrs.get("@pitch")
    if type(volume) is not int or not 1 <= volume <= 100 or pitch != 100:
        return None
    return rel, volume


def alias_for(rel, row):
    return ("BLUE_HOENN_Littleroot" if rel == LITTLEROOT else
            "BLUE_HOENN_" + row["sha"][:16])


def acquire(prefix, rel, row, game):
    need(SOURCE_TRACK.fullmatch(rel) and row["type"] == "blob" and
         re.fullmatch(r"[0-9a-f]{40}", row["sha"]) and
         type(row["size"]) is int and 0 < row["size"] < 4_000_000,
         "unexpected Hoenn music blob record")
    if rel == LITTLEROOT:
        need(row["sha"] == LITTLEROOT_BLOB, "wrong Littleroot source")
    alias = alias_for(rel, row)
    dest = all_parents(game / "Audio" / "BGM" / (alias + ".ogg"))
    if dest.exists():
        if not dest.is_file() or not valid_blob(dest.read_bytes(), row, ogg=True):
            return None  # Existing installation audio is never overwritten.
        raw = dest.read_bytes()
    else:
        stock = all_parents(game / rel)
        if stock.is_file() and valid_blob(stock.read_bytes(), row, ogg=True):
            raw = stock.read_bytes()
        else:
            try:
                request = Request(prefix + quote(rel, safe="/"), headers={"User-Agent": "Blue-MapID-Lab"})
                with urlopen(request, timeout=25) as stream:
                    raw = stream.read(row["size"] + 1)
            except (URLError, TimeoutError):
                return None  # Optional music must not prevent installing the game.
        need(valid_blob(raw, row, ogg=True), "Hoenn music blob digest differs: " + rel)
    if rel == LITTLEROOT:
        need(sha256(raw).hexdigest() == LITTLEROOT_SHA256, "Littleroot differs from prior verified audio")
    if not dest.exists():
        with dest.open("xb") as out:
            out.write(raw)
    return alias


def render(source, bindings):
    anchor = '2004=>["BLUE_HOENN_Littleroot",80].freeze}.freeze'
    need(source.count(anchor) == 1, "regional BGM adapter has changed")
    lines = []
    if 2004 not in bindings:
        lines.append(anchor.split("}.freeze")[0])
    for mid, (alias, volume) in sorted(bindings.items()):
        if mid == 2000:
            continue  # Existing opening hook already supplies the exact Littleroot track.
        need(type(mid) is int and 2001 <= mid <= 2210 and
             re.fullmatch(r"BLUE_HOENN_(?:Littleroot|[0-9a-f]{16})", alias) and
             type(volume) is int and 1 <= volume <= 100,
             "invalid regional BGM binding")
        lines.append(f'{mid}=>["{alias}",{volume}].freeze')
    return source.replace(anchor, ",\n                 ".join(lines) + "}.freeze")


def stage(game, scratch):
    # Authenticated maps already downloaded for the standard recipe. No events
    # or map bytes are copied; only each author's explicit autoplay selection.
    from hoenn_lab_inventory import PREFIX, REV, ROOT, read_entries
    game = all_parents(Path(game)).resolve(strict=True)
    scratch = all_parents(Path(scratch)).resolve(strict=True)
    need(game == ROOT / ".blue-work/kanto-mapid-reindexed-182" and
         scratch == ROOT.parent / "scratch" and ROOT.parent.name.startswith("recipe-"),
         "music staging must stay in the isolated installer recipe")
    return mount_verified_audio(game, scratch)


def stage_android_ci(game, scratch):
    """Reuse verified author bindings in the explicitly owned Android CI root."""
    import sys
    from hoenn_lab_inventory import ROOT
    game=all_parents(Path(game)).resolve(strict=True)
    scratch=all_parents(Path(scratch)).resolve(strict=True)
    runner=Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    need(sys.platform=="linux" and os.getenv("GITHUB_ACTIONS")=="true" and
         os.getenv("GITHUB_REPOSITORY")=="GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" and
         os.getenv("GITHUB_REF")=="refs/heads/qa/mapid-android-integrated-parity" and
         ROOT==Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True) and
         game==ROOT/".blue-work/kanto-mapid-reindexed-182" and
         scratch.parent==runner and scratch.name.startswith("android-kanto-stage-"),
         "Hoenn audio: the authorized Android disposable build is required")
    return mount_verified_audio(game, scratch, strict=True)


def mount_verified_audio(game, scratch, *, strict=False):
    from hoenn_lab_inventory import PREFIX, REV, ROOT, read_entries
    ledger, allowed = read_entries()
    catalog = json.loads((ROOT / "qa/mapid_lab/hoenn_lab_candidate.json").read_text(encoding="utf-8"))
    author = {row["source_id"]: row for row in catalog["maps"] if row["origin"] == "author"}
    need(catalog["author_revision"] == REV and set(author) == allowed and len(author) == 205 and
         len({r["id"] for r in author.values()}) == 205 and
         all(2000 <= r["id"] <= 2210 for r in author.values()), "wrong Hoenn map ownership")
    source = scratch / "blue-mapid-hr06-stage/source"
    plans = {}
    for source_id, row in author.items():
        rel = f"Data/Map{source_id:03d}.rxdata"
        raw = all_parents(source / rel).read_bytes()
        need(valid_blob(raw, ledger[rel]) and
             (ledger[rel]["size"], ledger[rel]["sha"]) == (row["size"], row["blob"]),
             "wrong Hoenn source map bytes")
        choice = track_for(loads(raw), ledger)
        if choice:
            plans[row["id"]] = choice
    need({mid: plans[mid][0] for mid in (2000, 2001, 2004)} ==
         {2000: LITTLEROOT, 2001: R101, 2004: LITTLEROOT}, "opening source music drifted")
    paths = sorted({rel for rel, _ in plans.values()})
    need(len({alias_for(rel, ledger[rel]).casefold() for rel in paths}) == len(paths),
         "Hoenn audio alias collision")
    with ThreadPoolExecutor(max_workers=6) as pool:
        installed = dict(zip(paths, pool.map(lambda rel: acquire(PREFIX, rel, ledger[rel], game), paths)))
    bindings = {mid: (installed[rel], volume) for mid, (rel, volume) in plans.items() if installed[rel]}
    if strict:
        need(len(paths)==37 and len(bindings)==len(plans) and all(installed.values()),
             "Hoenn audio: one or more exact author originals could not be verified")
    ruby = plain(game / OWNER)
    if bindings:
        ruby.write_bytes(render(ruby.read_text(encoding="utf-8"), bindings).encode("utf-8"))
    print("MAPID_HOENN_AUTHORED_BGM_STAGED",
          f"maps={len(bindings)}/211 source_cues={len(plans)} tracks={sum(bool(x) for x in installed.values())}/{len(paths)} "
          f"littleroot={int(2000 in bindings)} route101={int(2001 in bindings)} generated_maps=0",
          flush=True)
