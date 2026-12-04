"""AL01e: authenticate the stock item and check only a detached bag receipt."""
from dataclasses import dataclass
from hashlib import sha1
from pathlib import Path
import re
import sys

from alola_bridge_rescue_rule import require
from alola_festival_hau_gate import Festival, RING
from alola_welcome_iki_gate import Cue

STOCK_REV = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
PIN_ITEMS = "246538802c2cffd8be2630d14cb0539bce421084"
PIN_MECHANICS = "b09b0d5586aa1f7d5aad67bb45de91d5130512d3"
HISTORICAL_REWARD = "ZPOWERRING"
STOCK_RINGS = frozenset({"ZRING", HISTORICAL_REWARD})
VALID_ITEM = re.compile(r"[A-Z][A-Z0-9_]*\Z", re.ASCII)


def pinned(raw, expected):
    require(type(raw) is bytes and len(raw) < 100_000
            and sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest() == expected,
            "stock Decades item or battle mechanic blob was replaced")
    return raw.decode("utf-8-sig")


def items_by_id(source):
    items, current = {}, None
    for line in source.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        section = re.fullmatch(r"\[([A-Z][A-Z0-9_]*)\]", line)
        if section:
            key = section[1]
            require(key not in items, "duplicate PBS item")
            current = items[key] = {}
            continue
        key, sep, value = map(str.strip, line.partition("="))
        require(current is not None and bool(sep) and key not in current,
                "invalid or duplicate item property")
        current[key] = value
    return items


def verify_stock(items_raw, mechanics_raw):
    items = items_by_id(pinned(items_raw, PIN_ITEMS))
    mechanics = pinned(mechanics_raw, PIN_MECHANICS)
    ring_ids = frozenset(item for item,data in items.items()
                         if "ZRing" in data.get("Flags", "").split(","))
    require(ring_ids == STOCK_RINGS, "the specific stock Z-power pack has unexpected ring items")
    for item,name in {"ZRING":"Z-Ring", HISTORICAL_REWARD:"Z-Power Ring"}.items():
        data = items[item]
        require(data.get("Name") == name and data.get("Price") == "0"
                and set(data.get("Flags","").split(",")) == {"KeyItem","ZRing"},
                "missing original stock Z-Power key item contract")
    ring = mechanics.split("def pbHasZRing?(idxBattler)",1)[1].split("def pbGetZRingName",1)[0]
    moves = mechanics.split("def pbCanZMove?(idxBattler)",1)[1].split("def pbRegisterZMove",1)[0]
    require('item.has_flag?("ZRing")' in mechanics and
            "if pbOwnedByPlayer?(idxBattler)" in ring and "$bag.has?(item)" in ring and
            "Settings::NO_ZMOVE" in moves and "!battler.hasZMove?" in moves and
            "!pbHasZRing?(idxBattler)" in moves and "@zMove[side][owner] == -1" in moves,
            "expected native ring family and Z-Move restrictions not found")
    return {"reward":HISTORICAL_REWARD, "stock_ring_family":sorted(ring_ids),
            "item_blob":PIN_ITEMS, "rules_blob":PIN_MECHANICS, "installed":False, "native":False}


@dataclass(frozen=True)
class BagMoment:
    issuer: object
    player: object
    campaign: object
    transaction: object
    moment: str
    # Runtime catalogue is a future witnessed input from the exact item registry;
    # prototypes must not infer an equivalent ring from an English item name.
    flagged_z_rings: frozenset
    quantities: tuple


def observe_ring_delivery(festival, cue, *, inventory_owner, before, after):
    """Consume the ceremony only upon a single exact, scoped bag difference."""
    require(type(festival) is Festival and type(cue) is Cue
            and type(inventory_owner) is object
            and type(before) is BagMoment and type(after) is BagMoment
            and before.issuer is after.issuer is inventory_owner
            and before.player is after.player is festival.player
            and before.campaign is after.campaign is cue.campaign
            and type(before.transaction) is object and before.transaction is after.transaction
            and before.moment == "before" and after.moment == "after"
            and type(before.flagged_z_rings) is type(after.flagged_z_rings) is frozenset
            and before.flagged_z_rings == after.flagged_z_rings
            and STOCK_RINGS <= before.flagged_z_rings
            and all(type(item) is str and VALID_ITEM.fullmatch(item) for item in before.flagged_z_rings),
            "same-player, same-campaign evidence from this bag transaction is required")

    def counted(moment):
        pairs = moment.quantities
        require(type(pairs) is tuple and all(type(row) is tuple and len(row)==2
                and type(row[0]) is str and VALID_ITEM.fullmatch(row[0])
                and type(row[1]) is int and row[1]>0 for row in pairs),
                "bad bag item snapshot")
        counts = dict(pairs)
        require(len(counts)==len(pairs), "duplicate item in bag snapshot")
        return counts

    prior, current = counted(before), counted(after)
    require(not set(prior).intersection(before.flagged_z_rings)
            and current == {**prior,HISTORICAL_REWARD:1},
            "expected one exact Z-Power Ring and no other bag difference or prior equivalent")
    festival.ring(cue,RING,had=False,has=True)


if __name__=="__main__":
    print(verify_stock(*(Path(arg).read_bytes() for arg in sys.argv[1:])))
