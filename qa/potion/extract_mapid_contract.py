"""Extract only the native test routines from the pinned Decades input; never publish them."""
import hashlib
import json
from pathlib import Path
import re
import sys
import zlib

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.ruby_marshal import loads  # noqa: E402

SCRIPTS_SHA = "45a274306e513d760670d6b01803d9b12d797ce97efb388bbde6f73c18a52bda"
ITEMS_SHA = "8e488cd8cccc926c0ca01ae0ddaa512570a45399bebdff240a8cf9d73cd7d937"
POTIONS = ("POTION", "SUPERPOTION", "HYPERPOTION")


def checked(path, expected):
    data = Path(path).read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected original input: {Path(path).name}")
    return data


def span(text, start, end):
    a = text.index(start)
    return text[a:text.index(end, a + len(start))]


def main(scripts_path, items_path, output, amounts_path):
    raw = checked(scripts_path, SCRIPTS_SHA)
    want = (b"Event_Handlers", b"Item_Utilities", b"Item_Effects",
            b"Item_BattleEffects", b"Battler_ChangeSelf")
    code = {name: zlib.decompress(src).decode().replace("\r\n", "\n")
            for _, name, src in loads(raw) if name in want}
    assert set(code) == set(want)
    field = span(code[want[2]], "ItemHandlers::UseOnPokemon.add(:POTION,",
                 "ItemHandlers::UseOnPokemon.add(:ORANBERRY,")
    battle_can = span(code[want[3]], "ItemHandlers::CanUseInBattle.add(:POTION,",
                      "ItemHandlers::CanUseInBattle.add(:AWAKENING,")
    battle = span(code[want[3]], "ItemHandlers::BattleUseOnPokemon.add(:POTION,",
                  "ItemHandlers::BattleUseOnPokemon.add(:AWAKENING,")
    recover = span(code[want[4]], "  def pbRecoverHP(amt,",
                   "  def pbRecoverHPFromDrain(")
    items = checked(items_path, ITEMS_SHA).decode("utf-8-sig")
    sections = re.split(r"(?m)^\[([A-Z_0-9]+)\][ \t]*\r?$", items)
    by_id = dict(zip(sections[1::2], sections[2::2], strict=True))
    description = {p: re.search(r"(?m)^Description = (.+)$", by_id[p]).group(1)
                   for p in (*POTIONS, "MAXPOTION")}
    amounts = {p: int(re.search(r"\b(\d+) HP\b", description[p]).group(1)) for p in POTIONS}
    assert amounts == {"POTION": 20, "SUPERPOTION": 60, "HYPERPOTION": 120}
    assert "completely restore the max HP" in description["MAXPOTION"]
    Path(output).write_text("\n".join((code[want[0]], code[want[1]], field, battle_can,
                                      battle, "class ProbeBattler\n"+recover+"\nend")),
                            encoding="utf-8")
    Path(amounts_path).write_text(json.dumps(amounts), encoding="ascii")


if __name__ == "__main__":
    main(*sys.argv[1:])
