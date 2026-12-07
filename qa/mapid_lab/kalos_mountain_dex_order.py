"""Read-only, detached Gen VI Mountain Pokédex candidate; never allocates a slot."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import unittest

FILES = {
    "pokedexes.csv": "355c7b413dd1093c5c61791cabb74ac91b0d2e68",
    "pokemon_dex_numbers.csv": "b0a8b3a881877f549e77c30f6c23134c38a3b8f0",
    "pokemon_species.csv": "67f0da856d395bbe058cf961edce6ef2f805d1d8",
    "pokemon.txt": "039f1ec8e19aa0cd3328793ffeaf83a68ca9baef",
    "regional_dexes.txt": "c1a2fbebcd3e412965ed5f9385c59f2bad089e4e",
    "regional_dexes.dat": "0ae0c09ed12ffaacb6485e2d650036e9545d709c",
}
POKEAPI = "4fb0c595bc97d029b8b72c486bc2dd7311474360"
DECADES = "ff6091b23603b3298ad72a7584b02a51e1d01c0e"
SYMBOL = re.compile(r"[A-Z0-9_]{1,48}")


def check(cond, why):
    if not cond:
        raise ValueError(why)


def load_inputs(root):
    files = {}
    for name, expected in FILES.items():
        b = (root / name).read_bytes()
        braided = f"blob {len(b)}\0".encode("ascii") + b
        check(len(b) < 3_000_000 and hashlib.sha1(braided).hexdigest() == expected,
              f"unexpected pinned Git blob: {name}")
        files[name] = b
    return files


def csv_rows(b):
    return csv.DictReader(io.StringIO(b.decode("utf-8")))


def validate_rows(rows):
    check(tuple(r[0] for r in rows) == tuple(range(1, 152)), "non-contiguous Mountain order")
    check(len({r[1] for r in rows}) == 151 and len({r[2] for r in rows}) == 151,
          "duplicate Mountain species")
    checks = {1: (50, "DIGLETT"), 2: (51, "DUGTRIO"), 3: (328, "TRAPINCH"),
              148: (716, "XERNEAS"), 149: (717, "YVELTAL"),
              150: (718, "ZYGARDE"), 151: (150, "MEWTWO")}
    check(all(rows[n - 1][1:] == pair for n, pair in checks.items()), "X/Y anchors changed")


def mountain_rows(files):
    dex = [r for r in csv_rows(files["pokedexes.csv"]) if r["identifier"] == "kalos-mountain"]
    check(dex == [{"id": "14", "region_id": "6", "identifier": "kalos-mountain",
                   "is_main_series": "1"}], "not the Gen VI Mountain sub-dex")
    species = {int(r["id"]): r["identifier"] for r in csv_rows(files["pokemon_species.csv"])}
    names = re.findall(r"^\[([A-Z0-9_]+)\]", files["pokemon.txt"].decode("utf-8-sig"), re.M)
    counts = {k: names.count(k) for k in set(names)}
    rows = []
    for row in csv_rows(files["pokemon_dex_numbers.csv"]):
        if row["pokedex_id"] != "14":
            continue
        nat = int(row["species_id"])
        label = species[nat]
        check(re.fullmatch(r"[a-z]+", label) is not None, "unreviewed species identifier mapping")
        ident = label.upper()
        check(counts.get(ident) == 1, f"missing or ambiguous base species: {ident}")
        rows.append((int(row["pokedex_number"]), nat, ident))
    rows.sort()
    validate_rows(rows)
    return rows


class ArrayAndSymbols:
    """Subset decoder. No Ruby invocation, object construction or hooks."""
    def __init__(self, b):
        check(len(b) <= 50_000 and b[:2] == b"\x04\x08", "invalid compiled dex format")
        self.b, self.p, self.syms = b, 2, []

    def read(self, n):
        check(n >= 0 and self.p + n <= len(self.b), "truncated compiled dex")
        b = self.b[self.p:self.p + n]
        self.p += n
        return b

    def long(self):
        c = int.from_bytes(self.read(1), "little", signed=True)
        if c == 0:
            return 0
        if c >= 5:
            return c - 5
        if c <= -5:
            return c + 5
        return int.from_bytes(self.read(abs(c)), "little", signed=c < 0)

    def array_len(self, maximum):
        check(self.read(1) == b"[", "expected array, not Ruby object")
        n = self.long()
        check(0 <= n <= maximum, "invalid array length")
        return n

    def symbol(self):
        tag = self.read(1)
        if tag == b";":
            n = self.long()
            check(0 <= n < len(self.syms), "bad symbol reference")
            return self.syms[n]
        check(tag == b":", "expected symbol, not Ruby object")
        n = self.long()
        check(1 <= n <= 48, "invalid symbol length")
        s = self.read(n).decode("ascii")
        check((SYMBOL.fullmatch(s) is not None or s in {"NIDORANfE", "NIDORANmA"})
              and len(self.syms) < 3000, "invalid species symbol")
        self.syms.append(s)
        return s

    def decode(self):
        result = [tuple(self.symbol() for _ in range(self.array_len(2000)))
                  for _ in range(self.array_len(100))]
        check(self.p == len(self.b), "trailing compiled dex data")
        return result


def certify(files):
    rows = mountain_rows(files)
    ordered = tuple(r[2] for r in rows)
    source = files["regional_dexes.txt"].decode("utf-8-sig")
    captions = re.findall(r"^[ \t]*\[(\d+)\][ \t]*(?:#[ \t]*([^\r\n]+))?", source, re.M)
    slots = ArrayAndSymbols(files["regional_dexes.dat"]).decode()
    check([int(i) for i, _ in captions] == list(range(len(slots))) and len(slots) == 35,
          "pinned PBS captions and compiled slot inventory disagree")
    matches = [i for i, species in enumerate(slots) if species == ordered]
    check(matches == [], "native compiled slot changed; audit required")
    overlap = [len(set(v) & set(ordered)) for v in slots]
    check(captions[29][1].strip() == "Kalos Pokemon" and len(slots[29]) == 70 and overlap[29] == 15,
          "slot 29 must not be laundered as Mountain")
    check(len(slots[33]) == 869 and overlap[33] == 146, "native Beatha comparison changed")
    return {
        "scope": "gen6-xy-mountain-portable-reference-only",
        "proof": "pinned-reference-and-pinned-decades-compiled-inventory",
        "base": DECADES,
        "order_reference": {"repo": "PokeAPI/pokeapi", "revision": POKEAPI, "pokedex_id": 14},
        "native_slot": None,
        "native_exact_matches": matches,
        "native_slot_count": len(slots),
        "native_slot_audit": [{"slot": i, "rows": len(s), "intersection": overlap[i]}
                              for i, s in enumerate(slots)],
        "facts": [{"local": rank, "national": nat, "base_symbol": s} for rank, nat, s in rows],
        "installed_or_activated": False,
    }


def tests(files):
    class Checks(unittest.TestCase):
        def test_exact_reference(self):
            r = certify(files)
            self.assertEqual((len(r["facts"]), r["native_exact_matches"], r["native_slot"],
                              r["installed_or_activated"]), (151, [], None, False))

        def test_missing_or_reordered_entries(self):
            rows = mountain_rows(files)
            with self.assertRaises(ValueError):
                validate_rows(rows[:-1])
            rows[19], rows[20] = rows[20], rows[19]
            with self.assertRaises(ValueError):
                validate_rows(rows)

        def test_duplicate_symbol(self):
            rows = mountain_rows(files)
            rows[45] = (rows[45][0], rows[44][1], rows[44][2])
            with self.assertRaises(ValueError):
                validate_rows(rows)

        def test_reject_object_other_tags_and_trailing_bytes(self):
            binary = files["regional_dexes.dat"]
            for b in (binary[:2] + b"o" + binary[3:], binary[:-1], binary + b"0",
                      b"\x04\x08[\x06[\x06;\x05"):
                with self.subTest(binary_tail=b[-6:]):
                    with self.assertRaises(ValueError):
                        ArrayAndSymbols(b).decode()

        def test_legacy_nidoran_symbols_without_general_lowercase(self):
            slots = ArrayAndSymbols(files["regional_dexes.dat"]).decode()
            actual = {s for slot in slots for s in slot if not SYMBOL.fullmatch(s)}
            self.assertEqual(actual, {"NIDORANfE", "NIDORANmA"})
            with self.assertRaises(ValueError):
                ArrayAndSymbols(b"\x04\x08[\x06[\x06:\x08abc").decode()

        def test_no_native_slot_by_count_alone(self):
            doc = certify(files)
            self.assertEqual(doc["native_slot_audit"][29],
                             {"slot": 29, "rows": 70, "intersection": 15})
            self.assertEqual(doc["native_slot_audit"][33]["intersection"], 146)

    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Checks))
    check(result.wasSuccessful(), "reference audit tests failed")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    files = load_inputs(a.input)
    tests(files)
    doc = certify(files)
    out = a.output
    check(not out.exists() and not out.is_symlink(), "use a new detached output directory")
    out.mkdir()
    (out / "mountain-reference.json").write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    (out / "mountain-ordered-symbols.txt").write_text(
        "\n".join(r["base_symbol"] for r in doc["facts"]) + "\n", encoding="ascii")
    print("KALOS_MOUNTAIN_PORTABLE_OK facts=151 unique=151 slots_audited=35 native_exact=0 "
          "slot29_size=70 slot29_overlap=15 slot33_overlap=146 assigned=false installed=false")
