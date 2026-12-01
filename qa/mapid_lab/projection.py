"""W04a: validated cross-language map reference plan for disposable composition."""
import re
from dataclasses import dataclass

from registry import RegistryError, validate

FILENAME = re.compile(r"Map([0-9]{3,5})\.rxdata\Z")
ROLES = frozenset(("mapinfo-parent", "event-transfer", "connection-start", "connection-end",
                   "encounter-map", "map-metadata", "respawn", "dive", "fly", "world-map",
                   "region-start", "script-constant", "dynamic-callback"))


def need(ok, problem):
    if not ok:
        raise RegistryError(problem)


def map_file(id_):
    need(type(id_) is int and 1 <= id_ <= 10_000, "invalid input MapID")
    return f"Map{id_:03d}.rxdata"


def parse_map_file(filename):
    match = FILENAME.fullmatch(filename) if isinstance(filename, str) else None
    need(match is not None, "invalid map filename")
    id_ = int(match[1])
    need(map_file(id_) == filename, "noncanonical map filename")
    return id_


@dataclass(frozen=True)
class Source:
    profile: str
    revision: str
    id_: int


class Projection:
    """Resolve source provenance to one occupied stable identity; no integer guessing."""
    def __init__(self, registry, aliases):
        validate(registry)
        self.entries = {key: row for key, row in registry["maps"].items() if row["state"] == "occupied"}
        self.aliases = {}
        self.profile_revisions = set()
        for source, key in aliases:
            need(isinstance(source, Source)
                 and re.fullmatch(r"[a-z][a-z0-9_]{0,47}", source.profile or "")
                 and re.fullmatch(r"[a-f0-9]{40}", source.revision or ""), "inexact source provenance")
            map_file(source.id_)
            need(source not in self.aliases, f"ambiguous legacy identity {source}")
            need(key in self.entries, f"alias points to unpublished-in-lab map {key}")
            self.aliases[source] = key
            self.profile_revisions.add((source.profile, source.revision))

    def id_for(self, source, role):
        need(role in ROLES, "unknown map reference kind")
        need(isinstance(source, Source) and (source.profile, source.revision) in self.profile_revisions,
             "source profile and revision required")
        if role == "mapinfo-parent" and type(source.id_) is int and source.id_ == 0:
            return 0  # parent sentinel, not an allocated map
        map_file(source.id_)
        need(source in self.aliases, f"unresolved source map: {source}")
        return self.entries[self.aliases[source]]["id"]

    def reference(self, row):
        need(isinstance(row, dict) and set(row) == {"profile", "revision", "role", "value"}, "bad typed reference")
        role, value = row["role"], row["value"]
        src = lambda n: Source(row["profile"], row["revision"], n)
        if role == "event-transfer":
            # RGSS command 201 absolute/variable flag, map, X, Y, direction, fade.
            need(isinstance(value, list) and len(value) == 6 and all(type(i) is int for i in value),
                 "bad command-201 transfer")
            need(value[0] == 0, "variable transfer needs a separately attested target list")
            return [value[0], self.id_for(src(value[1]), role), *value[2:]]
        if role == "connection":
            need(isinstance(value, list) and len(value) == 6 and type(value[2]) is int and type(value[5]) is int
                 and (value[1], value[4]) in (("N", "S"), ("S", "N"), ("E", "W"), ("W", "E")),
                 "bad PBS connection")
            return [self.id_for(src(value[0]), "connection-start"), value[1], value[2],
                    self.id_for(src(value[3]), "connection-end"), value[4], value[5]]
        if role == "dynamic-callback":
            need(isinstance(value, list) and value and all(type(n) is int for n in value)
                 and len(value) == len(set(value)), "dynamic reference needs explicit attested destinations")
            return [self.id_for(src(n), role) for n in value]
        if role == "encounter-map":
            need(isinstance(value, str), "bad encounter ID")
            parsed = re.fullmatch(r"([1-9][0-9]{0,4})_([0-9]{1,5})", value)
            need(parsed is not None, "bad encounter ID")
            return f"{self.id_for(src(int(parsed[1])), role)}_{parsed[2]}"
        if role in ("respawn", "fly", "world-map", "region-start", "dive"):
            need(isinstance(value, list) and len(value) == 3 and all(type(i) is int for i in value),
                 f"bad {role} position")
            return [self.id_for(src(value[0]), role), *value[1:]]
        need(type(value) is int and role in ROLES, "untyped map ID")
        return self.id_for(src(value), role)


def export_map_index(projection, rows):
    """Inventory dry-run for a controlled source copy, not a map importer/write."""
    manifest = {}
    for source, filename, parent in rows:
        need(parse_map_file(filename) == source.id_, "filename disagrees with source provenance")
        number = projection.id_for(source, "map-metadata")
        need(number not in manifest, f"multiple source files for MapID {number}")
        manifest[number] = {"file": map_file(number),
                            "parent_id": projection.id_for(Source(source.profile, source.revision, parent), "mapinfo-parent")}
    need(all(row["parent_id"] == 0 or row["parent_id"] in manifest for row in manifest.values()),
         "projected index has orphan parents")
    return manifest
