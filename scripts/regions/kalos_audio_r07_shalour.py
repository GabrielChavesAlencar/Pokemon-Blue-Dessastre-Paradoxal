"""KA26 read-only cue projection. No playable URI or runtime priority hook."""
from pathlib import Path
import json

CATALOG = Path(__file__).resolve().parents[2] / "data/regions/kalos/ka26-audio-r07-shalour.json"
POLICY = "PRESERVE_EXISTING_NATIVE_AND_CONFIGURED_AUDIO"


def read_catalog():
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def project(map_symbols, *, compiled_events=False, battle_sources=False):
    doc = read_catalog()
    if ((doc["schema"], doc["region"], doc["scope"]) != (1, "KALOS", "R07_SHALOUR")
            or any(doc[x] is not False for x in ("activation", "writes_playback", "compiled_bindings"))
            or doc["missing"] != POLICY):
        raise ValueError("KA26_AUDIO_NOT_READ_ONLY")
    selected = set(map_symbols)
    out = {}
    for group in doc["map_groups"]:
        if group["kind"] != "BGM" or group["enabled"] is not False:
            raise ValueError("KA26_MAP_AUDIO_UNEXPECTED")
        for symbol in group["maps"]:
            if symbol in out:
                raise ValueError(f"KA26_DUPLICATE_AUDIO_SYMBOL:{symbol}")
            out[symbol] = {
                "category": group["category"], "cue_key": f"KALOS_MAP_{symbol}",
                "native_fallback": None,
                "reference_candidate": group["reference_candidate"],
            }
    scenes, seen = [], set()
    for cue in doc["scene_cues"]:
        if (not cue["maps"] or any(s not in out for s in cue["maps"])
                or cue["cue"] in seen or cue["kind"] not in {"BGM", "ME"}
                or cue["enabled"] is not False or cue["event_binding"] is not None):
            raise ValueError("KA26_UNEXPECTED_SCENE_CUE")
        seen.add(cue["cue"])
        included = sorted(selected & set(cue["maps"]))
        if included:
            scenes.append({
                "cue": cue["cue"], "kind": cue["kind"], "category": cue["category"],
                "maps_in_bundle": included, "event_binding": None,
                "required_context": cue["trigger"],
                "reference_candidate": cue["reference_candidate"],
                "status": ("HOLD_SYMBOLIC_EVENTS_ONLY" if not compiled_events
                           else "HOLD_BATTLE_SOURCE_NOT_INCLUDED" if cue["category"] == "batalha" and not battle_sources
                           else "HOLD_AUDIO_RIGHTS_FILE_AND_NATIVE_TRIGGER"),
            })
    return {
        "scope": doc["scope"], "status": "READ_ONLY_NO_AUDIO_BINDINGS",
        "activation": False, "default_audio": POLICY,
        "provenance": doc["provenance"],
        "map_cues": {s: out[s] for s in sorted(selected & set(out))},
        "scene_cues": sorted(scenes, key=lambda c: c["cue"]),
    }
