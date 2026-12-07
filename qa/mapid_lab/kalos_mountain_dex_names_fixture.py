"""Verify a detached Settings label-table candidate with exact Decades consumers."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile
import zlib

from qa.mapid_lab.kalos_mountain_dex_append import verify as compile_append, blob, extract
from qa.mapid_lab.kalos_mountain_dex_migration_fixture import native_metadata, OLD_SHA, NEW_SHA
from qa.mapid_lab.kalos_mountain_dex_order import ArrayAndSymbols, check
from server.ruby_marshal import loads

MORE = {
    "UI_Pokedex_Menu": {
        "id": 600567,
        "owner": "PokemonPokedexMenuScreen",
        "names": {
            "initialize": "95ca437728c76020724f04b9ac51f9a0adf49104ce861f766d93e7d9ce3d5d2a",
            "pbStartScreen": "696e9ed67bf1eb6e7a32983f58598b7d715d9f55e66ad81392e8c0e3b2aff371"
        }
    },
    "UI_Pokedex_Main": {
        "id": 818888,
        "owner": None,
        "names": {
            "pbDexEntry": "b2c925738de908bd88467140777476644432c8381b5321a20055f722329cf834"
        }
    },
    "Utilities": {
        "id": 705566,
        "owner": None,
        "names": {
            "pbGetRegionalDexLength": "26769d22de5adeeb5a51c4211a11de20cb964d2f81c32a8c77425e7311b284cc"
        }
    }
}


def native_menu(archive):
    records = loads(archive)
    out = {}
    for section, record in MORE.items():
        srcs = [p for i, n, p in records if i == record["id"] and n == section.encode("ascii")]
        check(len(srcs) == 1 and isinstance(srcs[0], bytes), f"unexpected native section {section}")
        z = zlib.decompressobj()
        raw = z.decompress(srcs[0], 150_000)
        check(z.eof and not z.unused_data and not z.unconsumed_tail, "bad or too-large native menu source")
        source = raw.decode("utf-8").replace("\r\n", "\n")
        if record["owner"] is not None:
            cls = re.escape(record["owner"])
            owners = re.findall(rf"^class {cls}\n[\s\S]*?^end$", source, re.M)
            check(len(owners) == 1, "wrong owner for native menu")
            source = owners[0]
        if section == "UI_Pokedex_Main":
            check(source.count("thisdex = Settings.pokedex_names[pbGetSavePositionIndex]") == 1
                  and source.count("dexname = (thisdex.is_a?(Array)) ? thisdex[0] : thisdex") == 1,
                  "native listing title no longer uses the save-position index")
        for name, digest in record["names"].items():
            p = rf"^([ \t]*)def {re.escape(name)}(?=[( \n])[^\n]*\n[\s\S]*?^\1end[ \t]*$"
            hits = list(re.finditer(p, source, re.M))
            check(len(hits) == 1, f"ambiguous method {section}::{name}")
            body = hits[0].group(0)
            check(sha256(body.encode("utf-8")).hexdigest() == digest, f"method drift {section}::{name}")
            out[(section, name)] = body
    return out


def verify(inputs):
    with tempfile.TemporaryDirectory(prefix="kalos-mountain-labels-qa-") as work:
        root = Path(work)
        mined = root / "compiled"
        compile_append(inputs, mined)
        old = (inputs / "regional_dexes.dat").read_bytes()
        new = (mined / "regional_dexes.QA-only.dat").read_bytes()
        check((sha256(old).hexdigest(), sha256(new).hexdigest()) == (OLD_SHA, NEW_SHA),
              "compiled layout differs")
        before, after = ArrayAndSymbols(old).decode(), ArrayAndSymbols(new).decode()
        check(after[:-1] == before and len(after[-1]) == 151, "not the exact append")
        (root / "tables.json").write_text(json.dumps([before, after]), encoding="ascii")
        (root / "old.dat").write_bytes(old)
        (root / "new.dat").write_bytes(new)
        archive = blob(inputs, "Scripts.rxdata")
        native, meta, menu = extract(archive), native_metadata(archive), native_menu(archive)
        outputs = {
            "profile.rb": [native[n] for n in ("initialize", "clear", "unlock", "unlocked?", "dexes_count",
                                                "refresh_accessible_dexes", "seen_any?")],
            "loader.rb": [native[n] for n in ("pbLoadRegionalDexes", "pbAllRegionalSpecies")] +
                         [menu[("Utilities", "pbGetRegionalDexLength")]],
            "metadata.rb": [meta[("Overworld_Metadata", "initialize")]],
            "settings.rb": [meta[("Settings", "self.pokedex_names")]],
            "menu.rb": [menu[("UI_Pokedex_Menu", n)] for n in ("initialize", "pbStartScreen")],
            "entry.rb": [meta[("UI_Pokedex_Main", n)] for n in ("pbGetPokedexRegion", "pbGetSavePositionIndex")] +
                         [menu[("UI_Pokedex_Main", "pbDexEntry")]],
        }
        for path, methods in outputs.items():
            (root / path).write_text("\n\n".join(methods) + "\n", encoding="utf-8")
        test = Path(__file__).with_name("kalos_mountain_dex_names_headless.rb")
        subprocess.run(["ruby", "--disable-gems", str(test), str(root)], check=True, timeout=40)
        print("KALOS_MOUNTAIN_NAMES_SOURCE_PINS_OK exact_stock_menu=true exact_stock_entry=true "
              "listing_title_same_index=true installed=false saves=false")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs", type=Path)
    verify(p.parse_args().inputs)
