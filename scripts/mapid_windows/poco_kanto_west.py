"""Render the released POCO Kanto west/south roles as native Essentials PBS.

This module does not admit preview maps, copy tilesets, or mount any package.
Only use its returned files after native map ownership and event binding pass.
"""
import json
from collections import Counter
from pathlib import Path

CATALOG = Path(__file__).with_name("poco_kanto_west_catalog.json")
PREFIX = "BLUE_KANTO_WEST_"
OWNED = {365, 369, 650}
KINDS = {"LandDay", "LandNight", "Water", "OldRod", "GoodRod", "SuperRod"}


def render(path=CATALOG):
    c = json.loads(Path(path).read_text(encoding="utf-8"))
    if c["schema"] != 1 or set(map(int, c["encounters"])) != OWNED:
        raise ValueError("Unexpected encounter ownership")
    names, handlers = set(), {}
    trainers, types, encounters = [], [], []
    for name, (visible, gender) in c["types"].items():
        if not name.isalpha() or not name.isupper() or gender not in (0, 1, 2):
            raise ValueError("Invalid trainer type")
        types += [f"[{PREFIX + name}]", f"Name = {visible}",
                  f"Gender = {('Male', 'Female', 'Mixed')[gender]}",
                  "BaseMoney = 32", "SkillLevel = 35", ""]
    for kind, name, party, events in c["teams"]:
        key = (kind, name)
        if key in names or kind not in c["types"] or not 1 <= len(party) <= 6:
            raise ValueError("Invalid trainer team")
        if any(char in name for char in "\n\r,[]"):
            raise ValueError("Unsafe trainer name")
        names.add(key)
        trainers.append(f"[{PREFIX + kind},{name},0]")
        for species, level in party:
            if not species.isascii() or not species.isalnum() or not 1 <= level <= 100:
                raise ValueError("Invalid trainer species or level")
            trainers.append(f"Pokemon = {species},{level}")
        trainers.append("")
        for mid, eid, linked in events:
            if mid not in OWNED or eid not in linked or (mid, eid) in handlers:
                raise ValueError("Invalid trainer event ownership")
            handlers[mid, eid] = (PREFIX + kind, name, tuple(linked))
    for (mid, eid), (kind, name, linked) in handlers.items():
        if any(handlers.get((mid, peer)) != (kind, name, linked) for peer in linked):
            raise ValueError(f"Unbound trainer peer: {mid}:{eid}")
    for mid, methods in sorted(c["encounters"].items(), key=lambda row: int(row[0])):
        encounters.append(f"[{int(mid):03}]")
        if not methods or not set(methods) <= KINDS:
            raise ValueError(f"Invalid encounter method: {mid}")
        for kind, data in methods.items():
            chance, table = data["chance"], data["vals"]
            if not 0 <= chance <= 100 or sum(row[0] for row in table) != 100:
                raise ValueError(f"Invalid encounter weights: {mid}:{kind}")
            encounters.append(f"{kind},{chance}")
            for weight, species, low, high in table:
                if not 0 < weight <= 100 or not 1 <= low <= high <= 100 or not species.isascii() or not species.isalnum():
                    raise ValueError(f"Invalid encounter: {mid}:{kind}")
                encounters.append(f"    {weight},{species},{low},{high}")
        encounters.append("")
    assert Counter(mid for mid, _ in handlers) == {365: 13, 650: 9}
    return {"trainer_types": "\n".join(types) + "\n",
            "trainers": "\n".join(trainers) + "\n",
            "encounters": "\n".join(encounters) + "\n", "events": handlers}
