"""Audit the actual Fling action row, stock item and synchronous stock bag methods."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import zlib

from server.ruby_marshal import loads

DIGESTS = {
    "PokemonBag": {
        "id": 458407,
        "add": "6e8136555352dee91f8f9877c79cfaafff87ac82d8d4ca059514f3cbcecdaf9d",
        "quantity": "c7ddc17e1e64e09aee3335dae0129828272af09b4543bf88a7c1485a9f8cd619",
        "self.add": "53e4b5502a5a225ce6bb049ebca342606926ac2165bd0786803402d444b469c9",
        "self.quantity": "70f3f1ee82c25a14bb03fef367f203fda48641d5532315e65996a6eff9385905"
    },
    "Item": {
        "id": 578333,
        "is_machine?": "12c7361fc3a5a148b63949a1402b88619dd65c2d87cc046e73504b4fb56b6c3a",
        "is_TM?": "bb0e8187c9ea3e5cd1d200b9b9cddec34fc3d467262b50f9837249ab1d1d3721",
        "is_HM?": "cfb29620121f332677dac12bf58fcc22a8bc997835b76c9e0e4a9d45798964e9",
        "is_TR?": "67c3869e633df367bf800fa4149a63eb521883f3249cf43f5c9df5db555d5cc0"
    }
}


def require(condition, hint):
    if not condition:
        raise ValueError(hint)


def blob(path, digest):
    data = path.read_bytes()
    require(len(data) < 2_500_000 and hashlib.sha1(f"blob {len(data)}\0".encode() + data)
            .hexdigest() == digest, f"unexpected source: {path.name}")
    return data


def methods(data):
    records = loads(data)
    out = {}
    for section, pins in DIGESTS.items():
        hit = [z for n, label, z in records if n == pins["id"] and label == section.encode()]
        require(len(hit) == 1, f"wrong section {section}")
        z = zlib.decompressobj()
        raw = z.decompress(hit[0], 150000)
        require(z.eof and not z.unconsumed_tail and not z.unused_data, "invalid zlib section")
        src = raw.decode("utf-8").replace("\r\n", "\n")
        for name, digest in pins.items():
            if name == "id":
                continue
            owned = src
            if section == "PokemonBag":
                owner = "module ItemStorageHelper" if name.startswith("self.") else "class PokemonBag"
                classes = re.findall(rf"^{owner}\n[\s\S]*?^end$", src, re.M)
                require(len(classes) == 1, f"wrong class/module for {name}")
                owned = classes[0]
            q = re.escape(name)
            matches = re.findall(rf"(^([ \t]*)def {q}\([^\n]*\n[\s\S]*?^\2end[ \t]*$)", owned, re.M)
            exact = [s for s, _ in matches] or re.findall(rf"^[ \t]*def {q};[^\n]*; end$", owned, re.M)
            require(len(exact) == 1 and hashlib.sha256(exact[0].encode()).hexdigest() == digest,
                    f"unverified native method {section}::{name}")
            out[name] = exact[0]
    section = [z for n, title, z in records if n == 128533 and title == b"Overworld"]
    require(len(section) == 1, "no exact item dialog source")
    stock = zlib.decompress(section[0]).decode()
    start = stock.index("def pbReceiveItem(")
    end = stock.index("\nend", start)
    handler = stock[start:end]
    require(handler.index("pbMessage(") < handler.index("$bag.add("), "stock receipt order changed")
    return out


def verify(input_dir, extracted):
    manifest = json.loads(blob(input_dir / "catalog.json", "d226d569e872c33b6655b2b41bec30efa45ccd21"))
    ids = {row["symbol"]: row["id"] for row in manifest["maps"]}
    require(ids["LOST_HOTEL_SUL"] == 5095 and ids["LOST_HOTEL_NORTE"] == 5094, "wrong authored map")
    builder = Path("scripts/regions/kalos_lost_hotel.py").read_text(encoding="utf-8")
    parsed = ast.parse(builder)
    nodes = {n.targets[0].id: n.value for n in parsed.body if isinstance(n, ast.Assign)
             and isinstance(n.targets[0], ast.Name)}
    room = dict(zip(map(ast.literal_eval, nodes["ACTIONS"].keys), nodes["ACTIONS"].values))
    south = ast.literal_eval(room["LOST_HOTEL_SUL"])
    require(south[1] == (3602, (16, 4), "HOTEL_FLING", "fling(get_self)") and
            builder.count("fling(get_self)") == 1, "wrong authored event linkage")
    items = blob(input_dir / "items.txt", "60a775df6b53c673a63b01bf662e86c27c91504e").decode("utf-8-sig")
    section = re.search(r"^\[TM56\]\s*\n(.*?)(?=^#-)", items, re.M | re.S)[1]
    require(re.search(r"^Move = FLING\s*$", section, re.M) and
            re.search(r"^FieldUse = TR\s*$", section, re.M), "stock TM56 source mismatch")
    code = methods(blob(input_dir / "Scripts.rxdata", "0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35"))
    extracted.write_text(
        "class PokemonBag\n" + "\n".join(code[n] for n in ("add", "quantity")) + "\nend\n" +
        "module ItemStorageHelper\n" + "\n".join(code[n] for n in ("self.add", "self.quantity")) + "\nend\n" +
        "class ItemFacade\n" + "\n".join(code[n] for n in ("is_TM?", "is_HM?", "is_TR?", "is_machine?")) + "\nend\n",
        encoding="utf-8")
    print("KALOS_FLING_SOURCE_LINK_OK map=5095 event=3602 tile=16,4 stock_tm56=FLING/TR native_bag=true installed=false")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("inputs", type=Path)
    a.add_argument("native", type=Path)
    args = a.parse_args()
    verify(args.inputs, args.native)
