"""Stage one Kanto Flash HM in the exact portable MapID recipe."""
from pathlib import Path
import re

from scripts.mapid_windows.deployment import all_parents, need, plain
from server.ruby_marshal import loads


HM = "HMFLASH"
OUTPUT = "items_blue_kanto_flash.txt"
SECTION = re.compile(rb"(?m)^\[([A-Z0-9_,]+)\][ \t]*(?:\r?\n|$)")
FIELD = re.compile(rb"(?m)^([A-Za-z]+)[ \t]*=[ \t]*([^#\r\n]*)(?:#[^\r\n]*)?")
MOVE_ROWS = ("Moves", "TutorMoves", "EggMoves")


def records(raw, keys):
    sections = list(SECTION.finditer(raw))
    for i, header in enumerate(sections):
        key = header[1].decode("ascii")
        if key not in keys:
            continue
        end = sections[i + 1].start() if i + 1 < len(sections) else len(raw)
        yield key, header.end(), end, raw[header.end():end]


def fields(raw, keys):
    output = {}
    for row in FIELD.finditer(raw):
        key = row[1].decode("ascii")
        if key not in keys:
            continue
        need(key not in output, f"Kanto Flash: duplicate source field {key}.")
        output[key] = row[2].strip().decode("ascii")
    return output


def check_item(data, *, pocket, field_use, move, nonconsumable=False):
    return (data.get("Pocket") == str(pocket) and data.get("FieldUse") == field_use and
            data.get("Move") == move and (not nonconsumable or data.get("Consumable") == "false"))


def voltorb_plan(raw):
    hit = list(records(raw, {"VOLTORB"}))
    need(len(hit) == 1, "Kanto Flash: missing or duplicate base Voltorb.")
    _, start, end, body = hit[0]
    moves = fields(body, MOVE_ROWS)
    if any("FLASH" in map(str.strip, moves.get(key, "").split(",")) for key in MOVE_ROWS):
        return raw
    # v21.1 Pokémon Essentials already lists FLASH in Voltorb's TutorMoves.
    # Restore only this one native compatibility if the compiled recipe's
    # original Pokémon table lost it. Other species keep native learnsets.
    nl = b"\r\n" if b"\r\n" in body else b"\n"
    tutors = [m for m in FIELD.finditer(body) if m[1] == b"TutorMoves"]
    if tutors:
        m = tutors[0]
        content = m[2].rstrip()
        extra = (b"," if content else b"") + b"FLASH"
        until = m.start(2) + len(content)
        return raw[:start + until] + extra + raw[start + until:]
    return raw[:start] + b"TutorMoves = FLASH" + nl + raw[start:end] + raw[end:]


def stage(game: Path):
    """Read native pocket metadata and add only a new, reusable Flash HM."""
    pbs = all_parents(Path(game) / "PBS")
    item_keys = {HM, "HM01", "HM05", "TM70"}
    rows = {}
    for path in sorted(pbs.glob("items*.txt")):
        for key, _, _, body in records(plain(path).read_bytes(), item_keys):
            need(key not in rows, f"Kanto Flash: duplicate item identity {key}.")
            rows[key] = fields(body, {"Pocket", "FieldUse", "Move", "Consumable"})
    raw_pocket = rows.get("TM70", {}).get("Pocket", "")
    need(raw_pocket.isascii() and raw_pocket.isdecimal() and int(raw_pocket) > 0,
         "Kanto Flash: machine pocket not found in the native TM70.")
    pocket = int(raw_pocket)
    need(check_item(rows["TM70"], pocket=pocket, field_use="TR", move="FLASH") and
         check_item(rows.get("HM01", {}), pocket=pocket, field_use="HM", move="CUT") and
         check_item(rows.get("HM05", {}), pocket=pocket, field_use="HM", move="WATERFALL"),
         "Kanto Flash: unexpected canonical Cut/Waterfall/Flash machine identities.")
    if HM in rows:
        need(check_item(rows[HM], pocket=pocket, field_use="HM", move="FLASH", nonconsumable=True),
             "Kanto Flash: existing HMFLASH conflicts with the native machine pocket.")
    target = plain(pbs / OUTPUT)
    pokemon = plain(pbs / "pokemon.txt")
    old = pokemon.read_bytes()
    updated = voltorb_plan(old)
    # Fail on inconsistent existing sources before writing either table.
    if HM not in rows:
        definition = (f"[{HM}]\nName = HM Flash\nNamePlural = HM Flash\nPocket = {pocket}\n"
                      "Price = 0\nFieldUse = HM\nConsumable = false\nMove = FLASH\n"
                      "Description = Ensina Flash. Em Kanto, ilumina cavernas com a Insígnia do Trovão.\n")
        with target.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(definition)
    if old != updated:
        pokemon.write_bytes(updated)
    print(f"MAPID_KANTO_FLASH_PBS_OK pocket={pocket} waterfall_preserved=1 voltorb=1")
    return pocket


def verify_compiled(game: Path, pocket):
    """Fail before sealing if the real compiler dropped a Pocket or a move."""
    items = loads(plain(game / "Data/items.dat").read_bytes())
    for key, move, kind in ((HM, "FLASH", 4), ("HM05", "WATERFALL", 4), ("TM70", "FLASH", 5)):
        row = items.get(key)
        need(getattr(row, "name", None) == "GameData::Item", f"Kanto Flash: compiled {key} is missing.")
        expected = {"@pocket": pocket, "@move": move, "@field_use": kind}
        if key == HM:
            expected["@consumable"] = False
        need(all(type(row.attrs.get(k)) is type(v) and row.attrs[k] == v for k, v in expected.items()),
             f"Kanto Flash: compiled {key} does not match its machine metadata.")
    species = loads(plain(game / "Data/species.dat").read_bytes())
    voltorb = species.get("VOLTORB")
    need(getattr(voltorb, "name", None) == "GameData::Species", "Kanto Flash: no compiled base Voltorb.")
    a = voltorb.attrs
    compatible = ("FLASH" in a.get("@tutor_moves", []) or "FLASH" in a.get("@egg_moves", []) or
                  any(row[1] == "FLASH" for row in a.get("@moves", []) if len(row) == 2))
    need(compatible, "Kanto Flash: the compiled Voltorb cannot learn Flash.")
    print(f"MAPID_KANTO_FLASH_COMPILED_OK pocket={pocket} reusable=1 waterfall_preserved=1 voltorb=1")
