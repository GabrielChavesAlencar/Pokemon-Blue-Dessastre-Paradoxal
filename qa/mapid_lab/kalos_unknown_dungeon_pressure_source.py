"""Pin exact Hall-era Unknown Dungeon event, stock assets and native slot resolver."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
import zlib

from server.ruby_marshal import loads

POKEMON = {
    "id": 204002,
    "ability_index": "3224d0bb86f7450158a2f567ba1086526366bb596367d0bd1c0a45825ea473b8",
    "ability_index=": "b2019319989debe2826eafd57ad57708f6be9d41748ee5270c59b39a9597eb6d",
    "ability_id": "7ef8075b6f2f9c308d80f654abf941cbcb15e16c12d492c45e077e0f88a03e3d"
}


def require(test, message):
    if not test:
        raise ValueError(message)


def blob(path, digest):
    raw = path.read_bytes()
    require(len(raw) < 2_500_000 and hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == digest,
            f"wrong pinned source: {path.name}")
    return raw


def section(data, name):
    m = re.search(rf"^\[{re.escape(name)}\][ \t]*\r?\n(.*?)(?=^#-+|^\[|\Z)", data, re.M | re.S)
    require(m is not None, f"missing stock entry {name}")
    return m[1]


def verify(root, extracted):
    catalog = json.loads(blob(root / "catalog.json", "d226d569e872c33b6655b2b41bec30efa45ccd21"))
    maps = {row["symbol"]: row["id"] for row in catalog["maps"]}
    require((maps["GRUTA_DESCONHECIDA"], maps["VILA_POKEMON"]) == (5059, 5160), "wrong authored chamber")
    path = Path("scripts/regions/kalos_unknown_dungeon.py")
    authored = blob(path, "605b265c9493ba0367df840f16fb3942fe42838f").decode()
    tree = ast.parse(authored)
    keys = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign)
            and isinstance(n.targets[0], ast.Name)}
    actions = keys["ACTIONS"]
    require(isinstance(actions, ast.Dict) and len(actions.keys) == 1
            and isinstance(actions.keys[0], ast.Name) and actions.keys[0].id == "CAVE"
            and ast.literal_eval(actions.values[0])[0] == (6101, (12, 6), "KALOS_UNKNOWN_MEWTWO", "interact"),
            "unexpected authored Mewtwo action")
    poke = section(blob(root / "pokemon.txt", "039f1ec8e19aa0cd3328793ffeaf83a68ca9baef")
                   .decode("utf-8-sig"), "MEWTWO")
    pressure = section(blob(root / "abilities.txt", "7aa4fac8a5c89addef4679a2575e1181cd6e01f8")
                       .decode("utf-8-sig"), "PRESSURE")
    require(pressure.strip().startswith("Name = Pressure"), "Pressure not registered")
    normal = re.search(r"^Abilities = ([A-Z,]+)[ \t]*$", poke, re.M)[1].split(",")
    hidden = re.search(r"^HiddenAbilities = ([A-Z,]+)[ \t]*$", poke, re.M)[1].split(",")
    require(normal == ["INTIMIDATE"] and hidden == ["UNNERVE", "NEUROFORCE", "PRESSURE", "PSYCHICSURGE", "LEVITATE"],
            "the audited Decades Mewtwo asset differs")
    archive = loads(blob(root / "Scripts.rxdata", "0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35"))
    match = [bytes(z) for ident, name, z in archive if ident == POKEMON["id"] and name == b"Pokemon"]
    require(len(match) == 1, "no exact Pokemon script")
    dec = zlib.decompressobj()
    raw = dec.decompress(match[0], 150000)
    require(dec.eof and not dec.unconsumed_tail and not dec.unused_data, "oversize/split sections")
    text = raw.decode().replace("\r\n", "\n")
    snippets = []
    for name, sha in POKEMON.items():
        if name == "id":
            continue
        m = re.findall(rf"(^([ \t]*)def {re.escape(name)}(?=[( \n])[^\n]*\n[\s\S]*?^\2end[ \t]*$)",
                       text, re.M)
        require(len(m) == 1 and hashlib.sha256(m[0][0].encode()).hexdigest() == sha,
                f"native resolver method changed: {name}")
        snippets.append(m[0][0])
    extracted.write_text("class Pokemon\n" + "\n\n".join(snippets) + "\nend\n", encoding="utf-8")
    print("KALOS_MEWTWO_SOURCE_ASSET_OK map=5059 event=6101 tile=12,6 old_normal_pressure=false "
          "decades_hidden_slot=4 pressure_registered=true gate_source_unchanged=true installed=false")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    verify(a.input, a.output)
