"""Read-only gate for the exact fixes bundled in a disposable Windows Kanto runtime.

This verifies installed source/cache identity and compiled Flash semantics. It
does not launch the game, inspect saves, or measure natural frame time.
"""
from hashlib import sha256
import json
from pathlib import Path
import zlib
from tempfile import TemporaryDirectory

from scripts.mapid_windows.deployment import all_parents, need
from scripts.mapid_windows.kanto_flash_machine import verify_compiled
from server.ruby_marshal import loads

PRESENTATION = "Blue Battle Presentation and Story"
PRESENTATION_DIR = "ZZZZ Blue Story and Presentation"
MUSIC = "Blue Music"
MUSIC_DIR = "ZZZZ Blue Music"
PILOT = "Blue Kanto Pilot"
PILOT_DIR = "ZZZZZ Blue Kanto Pilot"
MAX_SCRIPT = 2_000_000
MAX_CACHE = 32_000_000
START = "RegionStart.rb"
PRESENTATION_FILES = ("Economy.rb", "RegionTravel.rb", "RegionalPolicy.rb")


def direct(root, relative, limit=MAX_SCRIPT):
    path = all_parents(root / relative)
    need(path.is_file(), "missing runtime evidence: " + relative)
    with path.open("rb") as stream:
        result = stream.read(limit + 1)
    need(0 < len(result) <= limit, "empty or oversized runtime evidence: " + relative)
    return result


def eol(raw):
    return raw.replace(b"\r\n", b"\n")


def compiled_scripts(raw, expected):
    """Bounded Marshal/zlib proof; accept newline normalization but not source changes."""
    rows = loads(raw)
    need(isinstance(rows, list) and 1 <= len(rows) <= 2000, "unexpected compiled plugin table")
    by_name = set()
    checked = {}
    for row in rows:
        need(type(row) is list and len(row) == 3 and type(row[0]) is bytes and row[0] and
             row[0] not in by_name and type(row[2]) is list and len(row[2]) <= 8000,
             "malformed or duplicated compiled plugin")
        name = row[0]
        by_name.add(name)
        scripts = set()
        for pair in row[2]:
            need(type(pair) is list and len(pair) == 2 and type(pair[0]) is bytes and pair[0] and
                 pair[0] not in scripts and type(pair[1]) is bytes, "malformed or duplicate compiled script")
            filename, payload = pair
            scripts.add(filename)
            key = name, filename
            if key not in expected:
                continue
            decoder = zlib.decompressobj()
            try:
                script = decoder.decompress(payload, MAX_SCRIPT + 1)
            except zlib.error as exc:
                raise ValueError("bad compressed Kanto plugin script") from exc
            need(len(script) <= MAX_SCRIPT and decoder.eof and not decoder.unconsumed_tail and not decoder.unused_data,
                 "invalid compressed Kanto plugin boundary")
            wanted = expected[key]
            need(eol(script) == eol(wanted), "stale compiled Kanto plugin: " + filename.decode("ascii"))
            checked[filename.decode("ascii")] = sha256(eol(wanted)).hexdigest()
    need(len(checked) == len(expected), "Kanto runtime cache lacks an expected plugin/script owner")
    return checked


def rendered_start(project):
    # This is the same renderer the physical Windows recipe uses; it is not a
    # hand-picked substring that a previous install could accidentally satisfy.
    from qa.mapid_lab.kanto_reindexed_k06_native import render_gate
    spec = json.loads(direct(project, "qa/mapid_lab/kanto_remap_candidate.json"))
    maps = {row["source_id"]: row["candidate_id"] for row in spec["maps"].values()}
    maps.update({row["source_id"]: row["candidate_id"] for row in
                 spec["supplements"]["k06_celadon_services"]["maps"].values()})
    need(len(maps) == 182 and maps.get(87) == 348 and maps.get(93) == 352,
         "unexpected Kanto map scope for the connected route")
    raw = direct(project, "scripts/battle_polish/" + START)
    # runtime_kanto.prepare reads universal newlines and writes UTF-8 without BOM.
    out, labels = render_gate(eol(raw).decode("utf-8-sig"), maps, qa=False)
    need(not labels and "BlueMapIDLabWindows-v1" in out and "BLUE_MAPID_KR04D_NONCE" not in out,
         "runtime source contains a QA gate")
    from scripts.mapid_windows.regional_start_stage import combined_sources
    title = eol(direct(project, "scripts/battle_polish/TitleKanto.rb")).decode("utf-8-sig")
    adapter = eol(direct(project, "scripts/mapid_windows/RegionalStartRuntime.rb")).decode("utf-8-sig")
    _, installed = combined_sources(title, out, adapter)
    need(installed.count("BlueMapIDLabRegionalStart.enable!") == 1,
         "runtime starter adapter was not appended exactly once")
    return installed.encode("utf8")


def restore_pinned_phone(raw, manifest, token, git_blob):
    """Reverse only the reviewed original 141 destination edits; require the donor blob."""
    originals = {int(value) for value in manifest["maps"]}
    need(len(originals) == 207, "unexpected original Decades map inventory")

    def reverse(match):
        mid = int(match[2]) - 9000
        need(mid in originals, "installed fast-travel destination has no Decades owner")
        return match[1] + str(mid).encode("ascii")

    donor, count = token.subn(reverse, raw)
    need(count == 141 and git_blob(eol(donor)) == manifest["phone"],
         "installed fast travel cannot be traced to the exact original blob")
    return donor


def verified_hoenn_bindings(game, project, source):
    """Reconstruct the optional Hoenn cues from pinned donor maps and sealed audio."""
    from hoenn_lab_inventory import REV, read_entries
    from scripts.mapid_windows.hoenn_verified_bgm import (
        LITTLEROOT, LITTLEROOT_SHA256, R101, alias_for, track_for, valid_blob,
    )
    ledger, allowed = read_entries()
    catalog = json.loads(direct(project, "qa/mapid_lab/hoenn_lab_candidate.json"))
    rows = [row for row in catalog["maps"] if row["origin"] == "author"]
    owners = {row["source_id"]: row for row in rows}
    need(catalog["author_revision"] == REV and len(owners) == len(rows) == 205 and
         set(owners) == allowed and len({row["id"] for row in rows}) == 205 and
         all(type(row["id"]) is int and 2000 <= row["id"] <= 2210 for row in rows),
         "Hoenn cue replay: wrong owner inventory")
    source = all_parents(Path(source).absolute())
    need(source.is_dir(), "Hoenn cue replay: missing donor maps")
    planned = {}
    for source_id, row in owners.items():
        rel = f"Data/Map{source_id:03d}.rxdata"
        record = ledger[rel]
        data = direct(source, rel, limit=4_000_000)
        need((record["size"], record["sha"]) == (row["size"], row["blob"]) and
             valid_blob(data, record), f"Hoenn cue replay: wrong donor bytes at map {source_id}")
        cue = track_for(loads(data), ledger)
        if cue:
            planned[row["id"]] = cue
    need({mid: planned[mid][0] for mid in (2000, 2001, 2004)} ==
         {2000: LITTLEROOT, 2001: R101, 2004: LITTLEROOT}, "Hoenn cue replay: wrong opening")
    aliases = {rel: alias_for(rel, ledger[rel]) for rel, _ in planned.values()}
    need(len(set(alias.casefold() for alias in aliases.values())) == len(aliases), "Hoenn cue alias collision")
    present = set()
    audio = all_parents(game / "Audio" / "BGM")
    for rel, alias in sorted(aliases.items()):
        name = alias + ".ogg"
        file = all_parents(audio / name)
        if not file.exists():
            continue
        raw = direct(audio, name, limit=4_000_000)
        need(valid_blob(raw, ledger[rel], ogg=True) and
             (rel != LITTLEROOT or sha256(raw).hexdigest() == LITTLEROOT_SHA256),
             "Hoenn cue replay: mounted track differs from pinned blob: " + alias)
        present.add(rel)
    return {mid: (aliases[rel], volume) for mid, (rel, volume) in planned.items() if rel in present}


def rendered_physical_controls(game, project, start, travel, hoenn_source):
    """Replay Decades travel, regional audio and physical providers on scratch only."""
    from decades_9000 import git_blob
    from decades_9000_install import PHONE, PHONE_DESTINATION, scoped_references
    from scripts.mapid_windows.hoenn_verified_bgm import render as render_hoenn
    from scripts.mapid_windows.johto_verified_bgm import MAPS
    from scripts.mapid_windows.regional_opening_audio import render_johto
    from physical_prologue_native_stage import append_verified_provider
    index = loads(direct(game, "Data/MapInfos.rxdata"))
    need(type(index) is dict and len(index) == 991 and 1074 in index and
         all(type(mid) is int and mid > 0 for mid in index), "not the owned 991-map physical world")
    with TemporaryDirectory(prefix="kanto-proof-") as scratch:
        root = Path(scratch)
        plug = root / "Plugins" / PRESENTATION_DIR
        plug.mkdir(parents=True)
        elm = root / "Data" / "blue-mapid-johto-elm-prologue.rb"
        elm.parent.mkdir()
        elm.write_bytes(direct(project, "scripts/regions/JohtoElmMapIDPrologue.rb"))
        hoenn = verified_hoenn_bindings(game, project, hoenn_source)
        with_hoenn = render_hoenn(start.decode("utf8"), hoenn) if hoenn else start.decode("utf8")
        (plug / START).write_bytes(render_johto(with_hoenn,
            {mid: (row[2], 85) for mid, row in MAPS.items()}).encode("utf8"))

        # Dead reckoning from the vanilla track is insufficient: the recipe
        # first remaps Decades and stages the authenticated five-agent topology.
        rels = ("Data/MapInfos.rxdata", "Data/Map2000.rxdata", "Data/Map3002.rxdata")
        for rel in rels:
            (root / rel).write_bytes(direct(game, rel, limit=8_000_000))
        for name in ("Adventure.rb", "Campaign.rb"):
            (plug / name).write_bytes(direct(project, "scripts/battle_polish/" + name))
        (plug / "RegionTravel.rb").write_bytes(travel)
        manifest = json.loads(direct(project,"qa/mapid_lab/decades_9000_source.json"))
        installed_phone = direct(game, PHONE)
        phone = root / PHONE
        phone.parent.mkdir(parents=True)
        phone.write_bytes(restore_pinned_phone(installed_phone,manifest,PHONE_DESTINATION,git_blob))
        staged = scoped_references(project, root, manifest, {int(value) for value in manifest["maps"]})
        need(staged[PHONE] == installed_phone, "native fast travel forward projection changed")
        (plug / "RegionTravel.rb").write_bytes(staged[f"Plugins/{PRESENTATION_DIR}/RegionTravel.rb"])
        report = {"regions": {region: {"spawn": list(coords)} for region, coords in
            (("JOHTO",(1002,13,34,2)),("HOENN",(2004,25,6,2)),("SINNOH",(3000,9,8,2)))}}
        append_verified_provider(root, report, tuple(sorted(index)), installed=True)
        return {name: (plug / name).read_bytes() for name in (START,"RegionTravel.rb")}


def verify(game, project, *, pocket=9, physical=False, hoenn_source=None):
    game = all_parents(Path(game).absolute())
    project = all_parents(Path(project).absolute())
    expected = {}

    def attest(owner, directory, filename, wanted):
        raw = direct(game, f"Plugins/{directory}/{filename}")
        need(eol(raw) == eol(wanted), "wrong staged Kanto plugin: " + filename)
        expected[owner.encode("ascii"), filename.encode("ascii")] = raw

    controls = {name: direct(project, "scripts/battle_polish/" + name) for name in PRESENTATION_FILES}
    controls[START] = rendered_start(project)
    if physical:
        need(hoenn_source is not None, "physical Kanto readiness needs the verified Hoenn source")
        controls.update(rendered_physical_controls(game, project, controls[START],
                                                   controls["RegionTravel.rb"], hoenn_source))
    for name, wanted in controls.items():
        attest(PRESENTATION, PRESENTATION_DIR, name, wanted)
    attest(MUSIC, MUSIC_DIR, "BlueMusic.rb", direct(project, "scripts/music/BlueMusic.rb"))
    pilot = direct(game, f"Plugins/{PILOT_DIR}/KantoPilot.rb")
    base = eol(direct(project, "scripts/regions/KantoPilot.rb"))
    field = eol(direct(project, "scripts/regions/KantoK04Field.rb")).strip()
    normalized = eol(pilot)
    # Subsequent K05/K06 authored helper blocks may follow the K04 payload.
    need(normalized.startswith(base + b"\n" + field + b"\n") and
         normalized.count(b"  def self.route2_flash\n") == 1 and normalized.count(field) == 1,
         "Kanto Pilot lacks the exact Route 2 Flash aide")
    expected[PILOT.encode("ascii"), b"KantoPilot.rb"] = pilot
    cache = direct(game, "Data/PluginScripts.rxdata", limit=MAX_CACHE)
    witnessed = compiled_scripts(cache, expected)
    verify_compiled(game, pocket)
    return {"marker": "MAPID_KANTO_PLAYTEST_CACHE_ATTESTED", "count": len(witnessed),
            "script_sha256": witnessed, "flash_pocket": pocket,
            "native_gameplay_tested": False, "timing_measured": False, "release": False}
