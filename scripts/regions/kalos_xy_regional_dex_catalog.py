"""KA23.2: build the three numbered Kalos X/Y species reference lists.

Reads only caller-supplied, pinned PokéAPI CSVs; prints JSON to stdout.
Not an Essentials Pokédex writer or an encounter/availability registry.
"""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path

SOURCE_COMMIT = "de6760be38b60a3024f1d9054330ff265f0dc619"
SOURCE_URL = "https://github.com/PokeAPI/pokeapi"
SOURCE_BLOBS = {
    "pokedexes": "355c7b413dd1093c5c61791cabb74ac91b0d2e68",
    "pokemon_dex_numbers": "962cd75f2bc54e553663c91f6b25b674f3d6c489",
    "pokemon_species": "67f0da856d395bbe058cf961edce6ef2f805d1d8",
}
EXPECTED_COUNTS = {"KALOS_CENTRAL": 153, "KALOS_COASTAL": 153, "KALOS_MOUNTAIN": 151}
SOURCE_KEYS = {"kalos-central": "KALOS_CENTRAL", "kalos-coastal": "KALOS_COASTAL",
               "kalos-mountain": "KALOS_MOUNTAIN"}
SCOPE = "Species numbering only; no forms, encounter availability, runtime slots or unlocks."


def rows(directory, stem):
    path = directory / (stem + ".csv")
    raw = path.read_bytes()
    header = f"blob {len(raw)}\0".encode("ascii")
    if hashlib.sha1(header + raw).hexdigest() != SOURCE_BLOBS[stem]:
        raise ValueError(f"KA23_DEX_SOURCE_BLOB_MISMATCH:{path.name}")
    return csv.DictReader(io.StringIO(raw.decode("utf-8"), newline=""))


def catalogue(csv_directory):
    root = Path(csv_directory)
    dex_ids = {r["id"]: SOURCE_KEYS[r["identifier"]] for r in rows(root, "pokedexes")
               if r["region_id"] == "6" and r["identifier"] in SOURCE_KEYS}
    if len(dex_ids) != len(SOURCE_KEYS) or set(dex_ids.values()) != set(SOURCE_KEYS.values()):
        raise ValueError("KA23_DEX_SCOPE_UNAVAILABLE")
    species = {r["id"]: r for r in rows(root, "pokemon_species")}
    groups = {key: [] for key in EXPECTED_COUNTS}
    for n in rows(root, "pokemon_dex_numbers"):
        key = dex_ids.get(n["pokedex_id"])
        if key is None:
            continue
        pokemon = species[n["species_id"]]
        classification = ("mythical" if pokemon["is_mythical"] == "1" else
                          "legendary" if pokemon["is_legendary"] == "1" else "ordinary")
        groups[key].append({
            "regional_number": int(n["pokedex_number"]),
            "national_number": int(n["species_id"]),
            "source_species": pokemon["identifier"],
            "source_classification": classification,
        })
    lists = {}
    for key, expected in EXPECTED_COUNTS.items():
        group = sorted(groups[key], key=lambda e: e["regional_number"])
        if [e["regional_number"] for e in group] != list(range(1, expected + 1)):
            raise ValueError(f"KA23_DEX_NONCONTIGUOUS_NUMBERS:{key}")
        if len({e["national_number"] for e in group}) != expected:
            raise ValueError(f"KA23_DEX_DUPLICATED_SPECIES:{key}")
        lists[key] = {"numbered_species": expected, "entries": group}
    return {
        "schema": 1, "region": "KALOS", "generation_reference": "X_Y",
        "purpose": "DEX_NUMBER_REFERENCE_ONLY", "scope": SCOPE,
        "source": {
            "repository": SOURCE_URL, "commit": SOURCE_COMMIT, "directory": "data/v2/csv",
            "license": f"{SOURCE_URL}/blob/{SOURCE_COMMIT}/LICENSE.md", "blobs": SOURCE_BLOBS,
        },
        "activation": {"runtime_dex": False, "pbs": False, "site": False, "special_content": False},
        "regional_lists": lists,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_dir", type=Path, help="caller-supplied pinned PokéAPI data/v2/csv")
    args = parser.parse_args()
    print(json.dumps(catalogue(args.csv_dir), ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
