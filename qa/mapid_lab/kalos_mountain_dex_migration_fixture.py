"""Proof harness for a proposed Kalos Mountain profile migration. No profile files."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile
import zlib

from qa.mapid_lab.kalos_mountain_dex_append import verify as compile_append, blob, extract
from qa.mapid_lab.kalos_mountain_dex_order import ArrayAndSymbols, check
from server.ruby_marshal import loads

META_METHODS = {
    "Settings": {
        "self.pokedex_names": "37b20b2ef525a59985dbe181367cc352358d368b4584ee3f715ea5a1d8498781"
    },
    "Overworld_Metadata": {
        "initialize": "874206dd58140a106f6f17e28f855295fff1866fd95168c5c77595523ace40ab"
    },
    "UI_Pokedex_Main": {
        "pbGetPokedexRegion": "cd8aff409df3f288239a93107fe5e8d0f107c3fb51303de6c8889db3d80c5713",
        "pbGetSavePositionIndex": "b172d775d51a3609152108afd77b9c4e64053cf77dcdab28f9014e0e15872ce0"
    }
}
META_SECTION_IDS = {"Settings": 557516, "Overworld_Metadata": 953771, "UI_Pokedex_Main": 818888}
OLD_SHA = "3c574bcec648e2a3244638dc69035076a5d698033bf7f692bd1c4e3b4cd308d0"
NEW_SHA = "647a30aafdcc7854d3daa903104099105204a0ccf78e28b8c13b75e04a656abe"


def native_metadata(archive):
    records = loads(archive)
    methods = {}
    for section, named in META_METHODS.items():
        matches = [p for i, n, p in records if i == META_SECTION_IDS[section] and n == section.encode("ascii")]
        check(len(matches) == 1 and isinstance(matches[0], bytes), f"bad source section: {section}")
        z = zlib.decompressobj()
        data = z.decompress(matches[0], 150_000)
        check(z.eof and not z.unused_data and not z.unconsumed_tail, "split or oversized stock source")
        source = data.decode("utf-8").replace("\r\n", "\n")
        if section == "Settings":
            check(re.findall(r"^[ \t]*USE_CURRENT_REGION_DEX = (false|true)[ \t]*$", source, re.M) == ["false"],
                  "stock selection policy is not the fixed-menu policy")
        if section == "Overworld_Metadata":
            owners = re.findall(r"^class PokemonGlobalMetadata\n[\s\S]*?^end$", source, re.M)
            check(len(owners) == 1, "wrong class for saved global Pokédex cursor")
            source = owners[0]
        for name, expected_hash in named.items():
            pattern = rf"^([ \t]*)def {re.escape(name)}(?=[( \n])[^\n]*\n[\s\S]*?^\1end[ \t]*$"
            hit = list(re.finditer(pattern, source, re.M))
            check(len(hit) == 1, f"unexpected stock method location: {section}::{name}")
            method = hit[0][0]
            check(sha256(method.encode("utf-8")).hexdigest() == expected_hash,
                  f"stock method text changed: {section}::{name}")
            methods[(section, name)] = method
    return methods


def verify(inputs):
    with tempfile.TemporaryDirectory(prefix="kalos-mountain-profile-qa-") as work:
        root = Path(work)
        compile_append(inputs, root / "compile")
        old = (inputs / "regional_dexes.dat").read_bytes()
        new = (root / "compile" / "regional_dexes.QA-only.dat").read_bytes()
        check((sha256(old).hexdigest(), sha256(new).hexdigest()) == (OLD_SHA, NEW_SHA),
              "compiled shape does not match exact migration pins")
        old_slots, new_slots = ArrayAndSymbols(old).decode(), ArrayAndSymbols(new).decode()
        old_count, new_count = len(old_slots), len(new_slots)
        check(new_count == old_count + 1 and new_slots[:old_count] == old_slots and len(new_slots[-1]) == 151,
              "wrong exact append layout")
        # Only source tables and compiled candidates are staged. Synthetic profile
        # state is created afterwards in Ruby memory and is never serialized.
        (root / "tables.json").write_text(json.dumps([old_slots, new_slots]), encoding="ascii")
        (root / "old.dat").write_bytes(old)
        (root / "new.dat").write_bytes(new)
        archive = blob(inputs, "Scripts.rxdata")
        native = extract(archive)
        meta = native_metadata(archive)
        (root / "profile_methods.rb").write_text("\n\n".join(
            native[n] for n in ("initialize", "clear", "unlock", "unlocked?", "dexes_count",
                                "refresh_accessible_dexes", "seen_any?")
        ) + "\n", encoding="utf-8")
        (root / "loader.rb").write_text(
            native["pbLoadRegionalDexes"] + "\n\n" + native["pbAllRegionalSpecies"] + "\n", encoding="utf-8")
        (root / "global_methods.rb").write_text(meta[("Overworld_Metadata", "initialize")] + "\n", encoding="utf-8")
        (root / "ui_methods.rb").write_text("\n\n".join(
            meta[("UI_Pokedex_Main", m)] for m in ("pbGetPokedexRegion", "pbGetSavePositionIndex")
        ) + "\n", encoding="utf-8")
        (root / "settings_methods.rb").write_text(meta[("Settings", "self.pokedex_names")] + "\n", encoding="utf-8")
        probe = Path(__file__).with_name("kalos_mountain_dex_migration_headless.rb")
        subprocess.run(["ruby", "--disable-gems", str(probe), str(root)], check=True, timeout=40)
        print(f"KALOS_MOUNTAIN_MIGRATION_SHAPES_OK old_regional={old_count} new_regional={new_count} "
              f"old_sha256={OLD_SHA} new_sha256={NEW_SHA} real_saves=false production=false")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", type=Path)
    verify(p.parse_args().inputs)
