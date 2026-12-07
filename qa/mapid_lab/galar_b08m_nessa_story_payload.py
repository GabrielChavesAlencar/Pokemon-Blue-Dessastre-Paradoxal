"""Verify, but never install, a distinct Wyndon story trainer PBS candidate.

Witnesses and audited donor identity are inherited from B08m. Individual move
IDs are corroborated in https://www.serebii.net/swordshield/championcup.shtml.
The existing trainer type is reused solely for presentation. This does not
reuse any Battle Mode trainer record, reinterpret species stats/abilities,
allocate a map ID, add items to a player, run a fight or bind Stadium events.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

import galar_b08m_nessa_source_binding as donor
import galar_b08l_bede_finals_interruption as pre
from galar_postwick_pilot import check
from galar_route05 import read

STORY_KEY = "GALARIAN_SWSH_NESSA,Nessa,0"
MOVESETS = (
    "FIRSTIMPRESSION,LIQUIDATION,SWORDSDANCE,SHADOWCLAW",
    "ROOST,AIRSLASH,WATERPULSE,TAILWIND",
    "LIQUIDATION,THROATCHOP,ICEFANG,DRILLRUN",
    "SMARTSTRIKE,MEGAHORN,AQUARING,WATERFALL",
    "LIQUIDATION,JAWLOCK,ROCKTOMB,CRUNCH",
)
PINS = {
    "moves.txt": "5f5f330bbbe8e886ea00e95c5c9c52fc7e9ed9d3",
    "items_dynamax.txt": "86b3397903e1a332d0ae75002959248e349e9802",
    "dynamax_editors.rb": "41e04407d95986617ba443b2fc30a20d9cd3d106",
    "dynamax_mechanics.rb": "706957ab7d941c9b776886e1d0c4bf67505e7c38",
}


def sources(path):
    result = {}
    for name, expected in PINS.items():
        data = (path / name).read_bytes()
        check(hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest() == expected,
              f"unverified mechanic or data: {name}")
        result[name] = data.decode("utf-8-sig")
    return result


def compile_candidate(candidate, source):
    records = donor.sections(candidate)
    check(list(records) == [STORY_KEY], "require exactly the distinct story trainer key")
    body = records[STORY_KEY]
    before, *rest = re.split(r"(?m)^Pokemon[ \t]*=[ \t]*", body)
    check(before.strip() == "Items = DYNAMAXBAND", "only NPC's verified band goes in trainer inventory")
    check(len(rest) == 5, "require five exact story slots")
    moves = donor.sections(source["moves.txt"])
    out = []
    for i, (raw, (mon, level), move_set) in enumerate(zip(rest, donor.EXPECTED_TEAM, MOVESETS)):
        rows = [line.strip() for line in raw.splitlines() if line.strip()]
        option = "Gigantamax = true" if i == 4 else "NoDynamax = true"
        check(rows == [f"{mon},{level}", f"Moves = {move_set}", option],
              "wrong roster, level, moves, held item, form or Dynamax eligibility")
        check(all(m in moves for m in move_set.split(",")), "unknown move in pinned move registry")
        out.append({"species": mon, "level": level, "moves": move_set.split(","),
                    "gmax_factor": i == 4, "no_dynamax": i < 4, "dynamax_lvl": None})
    return out


def validate_mechanics(source):
    item = donor.sections(source["items_dynamax.txt"])["DYNAMAXBAND"]
    check(re.search(r"(?m)^Flags = KeyItem,DynamaxBand\r?$", item) is not None,
          "NPC-only allowance item lacks native flag")
    mechanics = source["dynamax_mechanics.rb"]
    check('item.has_flag?("DynamaxBand")' in mechanics and "trainer_items = pbGetOwnerItems(idxBattler)" in mechanics and
          "return true if trainer_items.include?(item)" in mechanics and
          "return false if !pbHasDynamaxBand?(idxBattler)" in mechanics,
          "native opponent-band eligibility changed")


def main(path):
    report = donor.audit(donor.load_pins(path), read("extended_registry.json"),
                         read("galar_lab_candidate.json"), "qa-A", pre.entry.fixtures(), pre.sample())
    check(not report["stadium_role_bound"] and not report["story_roster_installed"],
          "do not overlap installed story")
    source = sources(path)
    validate_mechanics(source)
    content = Path(__file__).with_suffix(".pbs.txt").read_text()
    party = compile_candidate(content, source)
    for bad in (
        content.replace("Nessa,0", "Nessa (1v1)"),
        content.replace("Items = DYNAMAXBAND", "Items = MEGARING,DYNAMAXBAND"),
        content.replace("GOLISOPOD,51", "QUAGSIRE,1"),
        content.replace("ICEFANG", "HYPERFANG"),
        content.replace("Gigantamax = true", "Form = 1"),
        content.replace("Gigantamax = true", "Gigantamax = true\n    Item = GIGANTAITE"),
        content.replace("NoDynamax = true", "Gigantamax = true", 1),
    ):
        try:
            compile_candidate(bad, source)
        except ValueError:
            continue
        raise AssertionError("altered payload accepted")
    (path / "candidate_party.json").write_text(json.dumps(party))
    print("MAPID_GALAR_B08M_NESSA_STORY_PAYLOAD_QA_OK candidates=1 slots=5 negative_cases=7 moves=20 held_items=0 native_battle=false installed=false")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
