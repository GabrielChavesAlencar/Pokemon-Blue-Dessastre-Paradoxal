"""Build a Sinnoh opening BGM proposal from the authenticated author ZIP.

No download, install, file write, renderer, save or engine operation here.
The installer may write the returned byte delta to its disposable runtime
only; audio bytes are never included in the application, repository or CI
artifacts. Keep the native map autoplayer rather than overriding globally.
"""
from collections.abc import Mapping
from copy import deepcopy
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from scripts.mapid_windows.deployment import all_parents, need
from scripts.regions.stage import serialize
from server.ruby_marshal import RubyObject, loads

ZIP_SHA256 = "79a7a4e4d176039daa9d3a2866540ced4daad4c9043a9a82378dae45a60e9e26"
ZIP_LIMIT = 120_000_000
MEMBER_LIMIT = 8_000_000
PREFIX = "BlueLab_Sinnoh_"
CREDITS = "PhantomFae (Sinnoh Maps); ENLS's Pre-Looped Music Library (loops/compilation); Game Freak/Nintendo (original music)"
AUTHORS = (
    "https://eeveeexpo.com/resources/1661/",
    "https://www.enls.eu/prelooped/",
)

# Scope follows the existing direct-source/private Sinnoh pilot, not a
# speculative map-wide fallback or a simple regional whole-world override.
TRACKS = {
    "Twinleaf": ("DPPT 006 Twinleaf Town", True),
    "Route201": ("DPPT 008 Route 201", True),
    "Lake": ("DPPT 009 Lake", False),
    "Sandgem": ("DPPT 016 Sandgem Town", True),
}
MAPS = {
    3000: ("Player Bedroom", "Twinleaf"),
    3001: ("Player House 1F", "Twinleaf"),
    3002: ("Twinleaf Town", "Twinleaf"),
    3003: ("Barry House", "Twinleaf"),
    3004: ("Route 201", "Route201"),
    3005: ("Lake Verity", "Lake"),
    3006: ("Sandgem Town", "Sandgem"),
    3007: ("Professor Rowan Laboratory", "Sandgem"),
    3008: ("Route 202", "Route201"),
    3009: ("Verity Lakefront", "Route201"),
}
EVENT_CLASSES = (
    "RPG::Event", "RPG::Event::Page", "RPG::Event::Page::Condition",
    "RPG::Event::Page::Graphic", "RPG::EventCommand", "RPG::MoveRoute",
    "RPG::MoveCommand",
)
INDEX = "Data/MapInfos.rxdata"


def map_path(mid):
    return f"Data/Map{mid}.rxdata"


def track_path(key, suffix=""):
    return f"Audio/BGM/{PREFIX}{key}{suffix}.ogg"


def digest(raw):
    return sha256(raw).hexdigest()


def member_specs():
    return {
        track_path(key, suffix): f"Sinnoh Maps/Audio/BGM/{stem}{suffix}.ogg"
        for key, (stem, night) in TRACKS.items()
        for suffix in (("", "_n") if night else ("",))
    }


def official_audio(archive_path):
    """One bounded read, exact archive pin, then only the seven named members."""
    archive_path = all_parents(Path(archive_path))
    need(archive_path.is_file(), "Sinnoh BGM: authenticated author ZIP missing")
    with archive_path.open("rb") as source:
        raw = source.read(ZIP_LIMIT + 1)
    need(len(raw) <= ZIP_LIMIT and digest(raw) == ZIP_SHA256,
         "Sinnoh BGM: official donor ZIP SHA-256 mismatch")
    checked = {}
    with ZipFile(BytesIO(raw)) as archive:
        for rel, name in member_specs().items():
            matches = [item for item in archive.infolist() if item.filename.casefold() == name.casefold()]
            need(len(matches) == 1, f"Sinnoh BGM: missing or ambiguous exact donor member {name}")
            info, = matches
            kind = (info.external_attr >> 16) & 0o170000
            need(info.filename == name and not info.is_dir() and kind in (0, 0o100000) and
                 not info.flag_bits & 1 and 24 <= info.file_size <= MEMBER_LIMIT,
                 f"Sinnoh BGM: unsafe or wrong donor member {name}")
            with archive.open(info) as item:
                audio = item.read(MEMBER_LIMIT + 1)
            need(len(audio) == info.file_size and audio.startswith(b"OggS") and
                 b"\x01vorbis" in audio[:4096], f"Sinnoh BGM: expected Vorbis member {name}")
            checked[rel] = audio
    return checked


def is_audio_record(row):
    return (isinstance(row, RubyObject) and row.name == "RPG::AudioFile" and
            set(row.attrs) == {"@name", "@volume", "@pitch"})


def proposal(runtime, archive_path, *, overlays=None):
    """Return (17 staged byte replacements, receipt), never writing caller inputs.

    When the physical overlay is detached, pass the already authenticated
    `overlays` mapping so its exact events/index win over the baseline file.
    Apply the returned delta in the same transaction after its physical files.
    """
    root = all_parents(Path(runtime).absolute())
    need(root.is_dir(), "Sinnoh BGM: expected mounted scratch runtime")
    overlays = {} if overlays is None else overlays
    need(isinstance(overlays, Mapping), "Sinnoh BGM: invalid overlay")
    bgm_folder = all_parents(root / "Audio" / "BGM")
    need(bgm_folder.is_dir(), "Sinnoh BGM: no pre-existing runtime BGM directory")
    existing = {p.stem.casefold() for p in bgm_folder.iterdir()}
    existing.update(Path(p).stem.casefold() for p in overlays if p.casefold().startswith("audio/bgm/"))
    expected = member_specs()
    need(all(Path(p).stem.casefold() not in existing for p in expected),
         "Sinnoh BGM: refusing to overwrite or shadow existing runtime audio")

    def effective(rel):
        path = all_parents(root / rel)
        raw = overlays.get(rel) if rel in overlays else path.read_bytes()
        need(type(raw) is bytes and bool(raw), f"Sinnoh BGM: missing runtime input {rel}")
        return raw

    index = loads(effective(INDEX))
    need(type(index) is dict, "Sinnoh BGM: invalid mounted map index")
    proposed = {}
    receipt_maps = {}
    for mid, (label, key) in MAPS.items():
        row = index.get(mid)
        need(isinstance(row, RubyObject) and row.name == "RPG::MapInfo" and
             row.attrs.get("@name") == label.encode("ascii"),
             f"Sinnoh BGM: expected map label {mid} {label}")
        rel = map_path(mid)
        old = effective(rel)
        world = loads(old)
        need(isinstance(world, RubyObject) and world.name == "RPG::Map",
             f"Sinnoh BGM: not an RPG::Map {mid}")
        attrs = world.attrs
        prior = attrs.get("@bgm")
        need(attrs.get("@autoplay_bgm") is False and is_audio_record(prior) and
             prior.attrs["@name"] == b"", f"Sinnoh BGM: refusing to replace map music {mid}")
        edited = deepcopy(world)
        edited.attrs.update({
            "@autoplay_bgm": True,
            "@bgm": RubyObject("RPG::AudioFile", {
                "@name": f"{PREFIX}{key}".encode("ascii"), "@volume": 100, "@pitch": 100,
            }),
        })
        data = serialize(edited, EVENT_CLASSES)
        reload = loads(data)
        need(reload == edited, f"Sinnoh BGM: data failed round-trip {mid}")
        reload.attrs.update({"@bgm": prior, "@autoplay_bgm": False})
        need(reload == world, f"Sinnoh BGM: non-BGM map data changed {mid}")
        proposed[rel] = data
        receipt_maps[str(mid)] = {"map": label, "key": key, "old_sha256": digest(old),
                                   "proposed_sha256": digest(data)}

    audio = official_audio(archive_path)
    need(audio.keys() == expected.keys(), "Sinnoh BGM: unexpected member inventory")
    proposed.update(audio)
    return proposed, {"scope": "SINNOH_OPENING_BGM_SOURCE_ONLY", "archive_sha256": ZIP_SHA256,
                      "maps": receipt_maps, "day_tracks": 4, "night_tracks": 3,
                      "tracks": {p: {"donor_member": expected[p], "sha256": digest(raw)}
                                 for p, raw in audio.items()},
                      "credits": CREDITS, "sources": AUTHORS, "native_playback_verified": False}


def verify_compiled(runtime, receipt):
    """Post-compile check, not a substitute for native playback validation."""
    root = all_parents(Path(runtime).absolute())
    need(receipt.get("scope") == "SINNOH_OPENING_BGM_SOURCE_ONLY" and
         receipt.get("archive_sha256") == ZIP_SHA256 and
         receipt["tracks"].keys() == member_specs().keys() and
         receipt["maps"].keys() == {str(mid) for mid in MAPS},
         "Sinnoh BGM: malformed staging receipt")
    for mid, (_, key) in MAPS.items():
        attrs = loads(all_parents(root / map_path(mid)).read_bytes()).attrs
        native = attrs["@bgm"]
        need(attrs["@autoplay_bgm"] is True and is_audio_record(native) and native.attrs ==
             {"@name": f"{PREFIX}{key}".encode("ascii"), "@volume": 100, "@pitch": 100},
             f"Sinnoh BGM: compiler dropped or changed map music {mid}")
    for rel, item in receipt["tracks"].items():
        need(digest(all_parents(root / rel).read_bytes()) == item["sha256"],
             "Sinnoh BGM: compiler dropped or changed exact source member " + rel)
    return True


# Three independently decoded reuses, bound to the exact assembled preimages.
FOLLOWUP = {
    3041: ("Route 219", "Route201", "e8ad840fd76c48b167e7c6232f0035ed2ac928bd1a50b4f91eabfff980ca7af6",
           "f8a706b3ffc85c9758b4ab0fec8a494695e66ee370a12ee8196b15f138ef2819"),
    3069: ("Lake Acuity", "Lake", "87cda28ca2bf7dcdfff28915a38b62ef8a2afad4f0a7975feb9a80a8c8481fa9",
           "5dd99a7f05d36acb69ef3517f08752df84bf608b24b4bb9b6604e69318b8cd52"),
    3087: ("Lake Valor", "Lake", "db01e2873d7b727465ee4ce00eb3637ab2a12715526e0b8d4cac9766bdc42580",
           "3306c52130001a1424fd5d3cfe5bfdee8031511759782068e5ba3abc84f1b969"),
}
FOLLOWUP_TRACKS = {
    track_path("Route201"): "34b9f79cfe3810b5947462f4e6e3e86f09d26d2f31cbbe6f7f365453e8c02f1b",
    track_path("Route201","_n"): "88255c11ac3e8888d4706376f80b46a38a73ecc7b33ca1f07028f4dba5c1e752",
    track_path("Lake"): "b9c322d55f7a941fac38b203fa2896e3fd9e0014ed9f8976feae8a84122e36a0",
}


def verified_followup(runtime, initial, *, overlays=None):
    """Derive only three new map byte strings; never rewrite the first ten or audio."""
    root=all_parents(Path(runtime).absolute())
    overlays={} if overlays is None else overlays
    need(isinstance(overlays,Mapping) and isinstance(initial,Mapping),"Sinnoh follow-up: invalid inputs")
    past={map_path(mid) for mid in MAPS} | member_specs().keys()
    need(set(initial)==past,"Sinnoh follow-up: initial opening package differs")
    need(all(digest(initial[name])==expected for name,expected in FOLLOWUP_TRACKS.items()),
         "Sinnoh follow-up: reused audio differs")
    def current(rel):
        return overlays[rel] if rel in overlays else all_parents(root/rel).read_bytes()
    index=loads(current(INDEX))
    need(type(index) is dict and len(index)==991,"Sinnoh follow-up: expected 991-map custody")
    delta={}
    for mid,(label,key,before,after) in FOLLOWUP.items():
        row=index.get(mid)
        need(isinstance(row,RubyObject) and row.name=="RPG::MapInfo","Sinnoh follow-up: map ID absent")
        actual=row.attrs["@name"].decode("utf8")
        normalize=lambda t:"".join(c for c in t.casefold() if c.isalnum())
        need(normalize(label) in normalize(actual),"Sinnoh follow-up: wrong map identity")
        rel=map_path(mid)
        raw=current(rel)
        need(digest(raw)==before,"Sinnoh follow-up: preimage differs "+rel)
        world=loads(raw)
        attrs=world.attrs
        prior=attrs.get("@bgm")
        need(world.name=="RPG::Map" and attrs["@autoplay_bgm"] is False and not attrs["@events"] and
             is_audio_record(prior) and prior.attrs["@name"]==b"","Sinnoh follow-up: non-empty source cue")
        edited=deepcopy(world)
        edited.attrs.update({"@autoplay_bgm":True,
            "@bgm":RubyObject("RPG::AudioFile",{"@name":f"{PREFIX}{key}".encode("ascii"),
                                                "@volume":100,"@pitch":100})})
        data=serialize(edited,EVENT_CLASSES)
        restored=loads(data)
        need(restored==edited and digest(data)==after,"Sinnoh follow-up: candidate differs "+rel)
        restored.attrs.update({"@autoplay_bgm":False,"@bgm":prior})
        need(restored==world,"Sinnoh follow-up: unrelated map change")
        delta[rel]=data
    return delta
