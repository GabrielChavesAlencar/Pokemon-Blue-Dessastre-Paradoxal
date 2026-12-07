"""Detached typed source policy for exact native-compiler output candidates.

This does not extend the Android final acceptance receipt or attest a run.
Static source provenance and inert family validation are necessary, not
sufficient: the private owner still pins preimages and the active guarded
compiler must produce the exact output digest receipt.
"""
import re

from server.ruby_marshal import Reader, RubyObject

DECLARED_DATA = {
    "Data/abilities.dat": "Ability", "Data/berry_plants.dat": "BerryPlant",
    "Data/dungeon_parameters.dat": "DungeonParameters", "Data/dungeon_tilesets.dat": "DungeonTileset",
    "Data/encounters.dat": "Encounter", "Data/items.dat": "Item",
    "Data/map_metadata.dat": "MapMetadata", "Data/metadata.dat": "Metadata",
    "Data/moves.dat": "Move", "Data/phone.dat": "PhoneMessage",
    "Data/player_metadata.dat": "PlayerMetadata", "Data/ribbons.dat": "Ribbon",
    "Data/species.dat": "Species", "Data/species_metrics.dat": "SpeciesMetrics",
    "Data/town_map.dat": "TownMap", "Data/trainer_types.dat": "TrainerType",
    "Data/trainers.dat": "Trainer", "Data/types.dat": "Type",
}
DIRECT_DATA = frozenset((
    "Data/map_connections.dat", "Data/messages_core.dat", "Data/messages_game.dat",
    "Data/move2anim.dat", "Data/regional_dexes.dat", "Data/trainer_lists.dat",
    "Data/PluginScripts.rxdata", "Data/PkmnAnimations.rxdata",
))
STATIC_AUDITED = DECLARED_DATA.keys() | DIRECT_DATA
# Not approved by the stock-data audit (some absent or shared), never accepted
# by verify_output_family. Directory / pattern mentions document protection.
CONDITIONAL_UNPROVEN = frozenset(("Data/shadow_pokemon.dat",))
SHARED_ARCHIVES = frozenset(("Data/MapInfos.rxdata","Data/Tilesets.rxdata","Data/System.rxdata",
                            "Data/CommonEvents.rxdata","Data/Scripts.rxdata"))
TEMP_ONLY = frozenset(("Data/blue-mapid-nuvema-metadata.txt",))
HEX = re.compile(r"[0-9a-f]{64}\Z")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def freeze_key(value, depth=0):
    check(depth <= 16, "Marshal compound key depth exceeded")
    if type(value) is list:
        return tuple(freeze_key(v, depth + 1) for v in value)
    check(type(value) in (type(None), bool, int, str, bytes),
          "unsupported compiled table hash key type")
    # A Ruby Bool and Integer are different keys; prevent Python collision.
    return (type(value).__name__, value)


class CompiledReader(Reader):
    """Marshal parser for review of data tables with Ruby array keys."""

    def read(self, depth=0):
        tag = self.data[self.i:self.i+1]
        if tag not in (b"{",b"}"):
            check(tag not in (b"C", b"e"), "unexpected Marshal class wrapper")
            return super().read(depth)
        self.nodes += 1
        check(depth <= 128 and self.nodes <= 1_000_000, "compiled Marshal structure exceeded")
        self.take(1)
        obj = {}
        self.objects.append(obj)
        for _ in range(self.count()):
            key = freeze_key(self.read(depth + 1))
            check(key not in obj, "duplicate compiled Marshal key")
            obj[key] = self.read(depth + 1)
        if tag == b"}":
            check(self.read(depth + 1) is None, "nonempty compiled Marshal hash default")
        return obj


def compiled_load(blob):
    stream = CompiledReader(blob)
    try:
        result = stream.read()
    except (IndexError, KeyError, TypeError, OverflowError, RecursionError) as exc:
        raise ValueError("invalid compiled Marshal references: " + type(exc).__name__ + " " + str(exc)) from exc
    check(stream.i == len(blob), "trailing compiled Marshal data")
    return result


def only_list(value, count=None):
    return type(value) is list and (count is None or len(value) == count)


def verify_output_family(relative, blob):
    """Reject protected, unknown and wrong-family payloads even if hash-listed."""
    check(relative in STATIC_AUDITED, "not an exact statically audited compiler output")
    data = compiled_load(blob)
    if relative in DECLARED_DATA:
        cls = "GameData::" + DECLARED_DATA[relative]
        check(type(data) is dict and data and all(type(v) is RubyObject and v.name == cls for v in data.values()),
              "wrong " + cls + " compiled family")
    elif relative == "Data/map_connections.dat":
        check(only_list(data) and all(only_list(row,6) for row in data), "wrong map connection family")
    elif relative in ("Data/messages_core.dat","Data/messages_game.dat"):
        check(only_list(data,31) and all(type(x) in (dict,list,type(None)) for x in data),
              "wrong messages family")
    elif relative == "Data/move2anim.dat":
        check(only_list(data,2) and all(type(x) is dict for x in data), "wrong move animation index family")
    elif relative == "Data/PkmnAnimations.rxdata":
        check((type(data) is RubyObject and data.name == "PBAnimations") or
              only_list(data), "wrong Pokémon animation payload family")
    elif relative == "Data/PluginScripts.rxdata":
        check(only_list(data) and data and all(only_list(row,3) and type(row[0]) is bytes and
              only_list(row[2]) and all(only_list(pair,2) and all(type(k) is bytes and k for k in pair) for pair in row[2])
              for row in data), "wrong plugin cache family")
    else:
        check(only_list(data) and all(only_list(row) for row in data), "wrong list-based compiled family")
    return True


def same_shape(before, observed, raw_outputs, *, expected_paths):
    """Detached inventory/digest cross-check; never reads, mutates, or launches.

    The owning installer supplies exact approved expected_paths and verifies
    independently the receipt that binds these bytes, including nonce/scope.
    Matching bytes alone cannot prove that a live compiler generated them.
    """
    from hashlib import sha256
    check(type(expected_paths) is frozenset and expected_paths and expected_paths <= STATIC_AUDITED,
          "expected outputs are not exact statically audited files")
    check(type(before) is dict and type(observed) is dict and type(raw_outputs) is dict and
          before.keys() == observed.keys() == raw_outputs.keys() == expected_paths,
          "native output, owner preimages and agreed paths must match exactly")
    for rel in sorted(expected_paths):
        for meta in (before[rel], observed[rel]):
            check(meta is None or (type(meta) is dict and meta.keys() == {"size","sha256"} and
                  type(meta["size"]) is int and 0 < meta["size"] <= 32_000_000 and type(meta["sha256"]) is str
                  and HEX.fullmatch(meta["sha256"])), "illegal owner or output file receipt")
        blob = raw_outputs[rel]
        check(type(blob) is bytes and 0 < len(blob) <= 32_000_000 and
              observed[rel] == {"size":len(blob), "sha256":sha256(blob).hexdigest()}, "output digest mismatch: " + rel)
        verify_output_family(rel,blob)
    return True
