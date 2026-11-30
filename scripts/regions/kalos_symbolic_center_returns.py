"""Offline geometry candidates only; never a native or installed checkpoint."""

from hashlib import sha256


STAGE = "SYMBOLIC_GEOMETRY_ONLY"
_COURIWAY_STAGE = ("couriway", "ISOLATED_SOURCE_NO_CAMPAIGN_ENTRY")
_SNOWBELLE_STAGE = ("snowbelle_approach", "ISOLATED_WITHOUT_GYM")
# Exact town-side trigger and standing anchors from the authored .port(...) calls.
_CENTERS = {
    "CENTRO_POKEMON_COURIWAY": (
        "COURIWAY", (9, 8), (9, 9), (_COURIWAY_STAGE,),
    ),
    "CENTRO_POKEMON_SNOWBELLE": (
        "SNOWBELLE", (10, 9), (10, 10), (_COURIWAY_STAGE, _SNOWBELLE_STAGE),
    ),
}
_ROOM_DOOR = (9, 11)
_ROOM_ANCHOR = (9, 10)
_INWARD = 8
_OUTWARD = 2


def _record(symbol, maps, files, fragments):
    record = maps.get(symbol)
    filename = f"{symbol}.rxdata"
    if not isinstance(record, dict) or record.get("file") != filename:
        return None
    raw = fragments.get(filename)
    if type(raw) is not bytes or not raw:
        return None
    digest = sha256(raw).hexdigest()
    if record.get("sha256") != digest or files.get(filename) != digest:
        return None
    return record


def _pair(value):
    if (type(value) in (list, tuple) and len(value) == 2
            and all(type(n) is int for n in value)):
        return tuple(value)
    return None


def _reciprocal(record, target, trigger, anchor, arrival, facing):
    ports = record.get("ports")
    if not isinstance(ports, list) or any(not isinstance(port, dict) for port in ports):
        return False
    matching = [port for port in ports if port.get("target") == target]
    if len(matching) != 1:
        return False
    port = matching[0]
    return (
        _pair(port.get("trigger")) == trigger
        and _pair(port.get("standing")) == anchor
        and _pair(port.get("arrival")) == arrival
        and type(port.get("arrival_direction")) is int
        and port["arrival_direction"] == facing
        and not any(key.startswith("requires_") for key in port if isinstance(key, str))
        and sum(_pair(other.get("trigger")) == trigger for other in ports) == 1
        and not any(_pair(other.get("trigger")) == anchor for other in ports)
    )


def plan_center_return(manifest, fragments, *, owner, stage, current_symbol, center_symbol):
    """Return one candidate for the explicitly selected symbolic Center, or None.

    owner, stage, and current_symbol describe the current offline composition,
    not a player or an installed game. A caller must not infer them from labels
    or positions. fragments holds staged bytes; this function opens no files.
    """
    if (owner != "KALOS" or stage != STAGE or type(center_symbol) is not str
            or current_symbol != center_symbol or center_symbol not in _CENTERS):
        return None
    if (not isinstance(manifest, dict) or not isinstance(fragments, dict)
            or type(manifest.get("schema")) is not int or manifest["schema"] != 1
            or manifest.get("region") != owner or manifest.get("status") != stage
            or manifest.get("installable") is not False
            or manifest.get("runtime_auto_enabled") is not False
            or "map_ids" not in manifest or manifest["map_ids"] not in (None, {})):
        return None
    town_symbol, town_door, town_anchor, required_stages = _CENTERS[center_symbol]
    if any(manifest.get(key) != value for key, value in required_stages):
        return None
    maps, files = manifest.get("maps"), manifest.get("files")
    if not isinstance(maps, dict) or not isinstance(files, dict):
        return None
    clinic = _record(center_symbol, maps, files, fragments)
    town = _record(town_symbol, maps, files, fragments)
    if clinic is None or town is None:
        return None
    if not (_reciprocal(town, center_symbol, town_door, town_anchor, _ROOM_ANCHOR, _INWARD)
            and _reciprocal(clinic, town_symbol, _ROOM_DOOR, _ROOM_ANCHOR, town_anchor, _OUTWARD)):
        return None
    return {
        "schema": 1,
        "region": "KALOS",
        "status": "SYMBOLIC_RETURN_CANDIDATE_ONLY",
        "native_checkpoint_verified": False,
        "runtime_auto_enabled": False,
        "center": {"symbol": center_symbol, "standing": _ROOM_ANCHOR, "facing": _INWARD},
        "return": {"symbol": town_symbol, "standing": town_anchor, "facing": _OUTWARD},
    }
