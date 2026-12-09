"""Restore the exact previously released Android Flash item in an isolated MapID build.

The old save's item identity stays the same. No SaveData access, no menu
catch-all, no rewriting the registry at runtime and no HM05 remapping.
"""
from pathlib import Path
import re

from server.ruby_marshal import loads

ITEM = "BLUE_KANTO_HM_FLASH"
PBS = "PBS/items_blue_kanto_flash.txt"
POLICY = "Plugins/ZZZZ Blue Story and Presentation/RegionalPolicy.rb"
PILOT = "Plugins/ZZZZZ Blue Kanto Pilot/KantoPilot.rb"
ITEM_SOURCE = b"""[BLUE_KANTO_HM_FLASH]
Name = HM Kanto
NamePlural = HMs Kanto
Pocket = 9
Price = 0
FieldUse = HM
Consumable = false
Move = FLASH
Description = Teaches Flash to a compatible Pokemon. It can illuminate dark caves.
"""
SECTION = re.compile(rb"(?m)^[ \t]*\[([A-Za-z0-9_]+)\][ \t]*(?:#.*)?\r?$")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def item_fields(tables):
    rows = {}
    for raw in tables.values():
        hits = list(SECTION.finditer(raw.removeprefix(b"\xef\xbb\xbf")))
        raw = raw.removeprefix(b"\xef\xbb\xbf")
        for index, match in enumerate(hits):
            key = match[1].decode("ascii").upper()
            if key not in (ITEM, "HM05", "TM70", "HMFLASH"):
                continue
            need(key not in rows, "Kanto Flash: duplicate machine " + key)
            end = hits[index + 1].start() if index + 1 < len(hits) else len(raw)
            fields = {}
            for line in raw[match.end():end].splitlines():
                field, sep, value = line.partition(b"=")
                field = field.strip()
                if not sep or field not in (b"Pocket", b"FieldUse", b"Move", b"Consumable"):
                    continue
                need(field not in fields, "Kanto Flash: duplicate machine field")
                fields[field] = value.split(b"#", 1)[0].strip()
            rows[key] = fields
    return rows


def machine(pocket, field_use, move, reusable=False):
    values = {b"Pocket": str(pocket).encode("ascii"), b"FieldUse": field_use, b"Move": move}
    if reusable:
        values[b"Consumable"] = b"false"
    return values


def matches(row, expected):
    return all(row.get(key) == value for key, value in expected.items())


def plan_item(tables):
    rows = item_fields(tables)
    need(ITEM not in rows, "Kanto Flash: legacy item already exists; no duplicate written")
    need(matches(rows.get("HM05", {}), machine(9, b"HM", b"WATERFALL")) and
         matches(rows.get("TM70", {}), machine(9, b"TR", b"FLASH")),
         "Kanto Flash: native Waterfall/TM70 identity differs")
    if "HMFLASH" in rows:
        need(matches(rows["HMFLASH"], machine(9, b"HM", b"FLASH", True)),
             "Kanto Flash: conflicting HMFLASH identity")
    return ITEM_SOURCE


DEFINITION = r'''  KANTO_FLASH_IDS = [:BLUE_KANTO_HM_FLASH, :HMFLASH, :HM05].freeze

  def self.kanto_flash_hm_ids
    return [] unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    KANTO_FLASH_IDS.select do |id|
      item = GameData::Item.try_get(id)
      item && item.id == id && item.is_HM? && item.move == :FLASH
    end
  end

'''
OWNERSHIP = "    return :hm unless hm_owned?(move_id)\n    return :pokemon unless selected"
NEW_OWNERSHIP = """    has_tool = if move_id == :FLASH
                 $bag && kanto_flash_hm_ids.any? { |id| $bag.has?(id) }
               else
                 hm_owned?(move_id)
               end
    return :hm unless has_tool
    return :pokemon unless selected"""
AIDE_IDS = "    ids = [:HM05,:HMFLASH].select { |id| GameData::Item.exists?(id) }"
AIDE_ELIGIBILITY = '    if $player.pokedex.owned_count(0) < 10'
AIDE_RECEIPT_TEST = '    if flags.include?(key) || owned'
AIDE_RECEIPT = '    flags << key'
AIDE_NEW_KEY = '    granted = "KANTO_021_FLASH_AIDE_REAL_HM"'
AIDE_GRANT = "    return false unless pbReceiveItem(ids.first)"


def replace_once(raw, old, new):
    need(raw.count(old) == 1, "Kanto Flash: exact D99 Ruby anchor differs")
    return raw.replace(old, new, 1)


def text_patch(raw, edits):
    newline = b"\r\n" if b"\r\n" in raw else b"\n"
    text = raw.replace(b"\r\n", b"\n").decode("utf-8")
    for old, new in edits:
        text = replace_once(text, old, new)
    return text.encode("utf-8").replace(b"\n", newline)


def plan(tables, policy, pilot):
    # Finish all collision/identity/anchor checks before mutating the workshop.
    item = plan_item(tables)
    policy = text_patch(policy, (
        ("  def self.state\n", DEFINITION + "  def self.state\n"),
        (OWNERSHIP, NEW_OWNERSHIP),
        ("    GameData::Item.each do |item|\n",
         "    GameData::Item.each do |item|\n      next if item.id == :BLUE_KANTO_HM_FLASH\n"),
    ))
    pilot = text_patch(pilot, (
        (AIDE_IDS, AIDE_NEW_KEY + "\n    ids = BlueRegionalPolicy.kanto_flash_hm_ids"),
        (AIDE_RECEIPT_TEST, "    if flags.include?(granted) || owned"),
        (AIDE_ELIGIBILITY, "    if !flags.include?(key) && $player.pokedex.owned_count(0) < 10"),
        (AIDE_RECEIPT + "\n", AIDE_RECEIPT + " unless flags.include?(key)\n    flags << granted\n"),
        (AIDE_GRANT, "    return false unless pbReceiveItem(ids.first) && $bag.has?(ids.first)"),
    ))
    return {PBS: item, POLICY: policy, PILOT: pilot}


def stage(game):
    """Apply only to the caller-owned newly assembled workshop, never a live install."""
    game = Path(game)
    need(game == game.resolve(strict=True) and game.is_dir() and
         (game / "Data/blue-compile-request.txt").is_file(), "Kanto Flash: missing scoped workshop")
    need(not (game / PBS).exists() and not (game / PBS).is_symlink(),
         "Kanto Flash: output already exists")
    def read(path):
        need(path.is_file() and path.resolve(strict=True) == path and not path.is_symlink(),
             "Kanto Flash: nonregular or redirected source")
        need(0 < path.stat().st_size <= 8_000_000, "Kanto Flash: source size outside review")
        return path.read_bytes()
    tables = {p.name: read(p) for p in sorted((game / "PBS").glob("items*.txt"))}
    previous = {rel: read(game / rel) for rel in (POLICY, PILOT)}
    changes = plan(tables, previous[POLICY], previous[PILOT])
    touched = []
    try:
        for rel, raw in changes.items():
            with (game / rel).open("xb" if rel == PBS else "r+b") as out:
                touched.append(rel)
                out.write(raw)
                out.truncate()
    except Exception:
        for rel in reversed(touched):
            if rel == PBS:
                (game / rel).unlink()
            else:
                (game / rel).write_bytes(previous[rel])
        raise
    return frozenset(changes)


def verify_catalogue(raw):
    """Verify the real compiler output before it can become a gameplay candidate."""
    items = loads(raw)
    need(type(items) is dict, "Kanto Flash: invalid compiled catalogue")
    for id, move, kind, reusable in ((ITEM, "FLASH", 4, True),
                                     ("HM05", "WATERFALL", 4, True),
                                     ("TM70", "FLASH", 5, False)):
        row = items.get(id)
        expected = {"@id": id, "@pocket": 9, "@move": move, "@field_use": kind}
        if reusable:
            expected["@consumable"] = False
        need(getattr(row, "name", None) == "GameData::Item" and
             all(type(row.attrs.get(key)) is type(value) and row.attrs[key] == value
                 for key, value in expected.items()), "Kanto Flash: invalid native entry " + id)
