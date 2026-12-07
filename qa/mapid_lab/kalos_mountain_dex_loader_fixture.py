"""Stock ordered loader on synthetic in-memory objects only, not file reads."""
import argparse
from hashlib import sha1, sha256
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


def loader_sources(archive, plugin):
    stock = {
        "SaveData_Value": (9589, "fe873c1af03557b56746d0c62b6fd7fcc690930d2ba8dd63868c115fe4783c74"),
        "Game_SaveValues": (508935, "f36bf94c67b53b739847eabde4ebf285b6deedea3649def065f3ef190e78a665"),
        "StartGame": (312799, "19bba15fbff1d52adebff944d9e0498c7ea58206a072b02ae25c4bcb54c58e32"),
    }
    rows = loads(archive)
    output = {}
    for title, (identity, digest) in stock.items():
        found = [payload for ident, label, payload in rows if ident == identity and label == title.encode("ascii")]
        check(len(found) == 1, f"unexpected source identity: {title}")
        z = zlib.decompressobj()
        raw = z.decompress(found[0], 150_000)
        check(z.eof and not z.unused_data and not z.unconsumed_tail, "bad archive section")
        text = raw.decode("utf-8").replace("\r\n", "\n")
        if title == "StartGame":
            picked = list(re.finditer(r"^([ \t]*)def self\.load\([^\n]*\n[\s\S]*?^\1end[ \t]*$",
                                      text, re.M))
            check(len(picked) == 1, "ambiguous Game.load")
            text = picked[0][0]
        check(sha256(text.encode("utf-8")).hexdigest() == digest, f"loader source drift: {title}")
        output[title] = text
    check(len(plugin) < 100_000 and sha1(f"blob {len(plugin)}\0".encode("ascii") + plugin)
          .hexdigest() == "a4ef19231e504157ce39ab3161a416bcb840d719", "Auto Multi Save source drift")
    script = plugin.decode("utf-8-sig").replace("\r\n", "\n")
    check(script.count("Game.load(@save_data)") == 1 and
          re.search(r"when cmd_continue\s+@scene\.pbEndScene\s+Game\.load\(@save_data\)\s+return", script) and
          re.search(r"def self\.get_newest_save_slot[\s\S]*?self\.read_from_file\(full_path\)", script) and
          not re.search(r"def self\.load\(", script),
          "mounted Auto Multi Save boundary changed")
    return output


def verify(inputs, branch_fixture=None):
    with tempfile.TemporaryDirectory(prefix="kalos-mountain-loader-qa-") as scratch:
        root = Path(scratch)
        compile_append(inputs, root / "compiled")
        old = (inputs / "regional_dexes.dat").read_bytes()
        new = (root / "compiled" / "regional_dexes.QA-only.dat").read_bytes()
        check((sha256(old).hexdigest(), sha256(new).hexdigest()) == (OLD_SHA, NEW_SHA),
              "unverified compiled tables")
        (root / "old.dat").write_bytes(old)
        (root / "new.dat").write_bytes(new)
        original, candidate = ArrayAndSymbols(old).decode(), ArrayAndSymbols(new).decode()
        check(candidate[:-1] == original and len(candidate[-1]) == 151, "wrong appendix")
        (root / "tables.json").write_text(json.dumps([original, candidate]), encoding="ascii")
        stock = blob(inputs, "Scripts.rxdata")
        native, metadata = extract(stock), native_metadata(stock)
        loader = loader_sources(stock, (inputs / "auto-multisave.rb").read_bytes())
        methods = {
            "pokedex": [native[k] for k in ("initialize", "clear", "unlock", "unlocked?", "dexes_count",
                                            "refresh_accessible_dexes", "seen_any?")],
            "regional": [native[k] for k in ("pbLoadRegionalDexes", "pbAllRegionalSpecies")],
            "metadata": [metadata[("Overworld_Metadata", "initialize")]],
            "settings": [metadata[("Settings", "self.pokedex_names")]],
        }
        methods.update({k: [v] for k, v in loader.items()})
        for name, bodies in methods.items():
            (root / (name + ".rb")).write_text("\n\n".join(bodies) + "\n", encoding="utf-8")
        ruby = Path(__file__).with_name("kalos_mountain_dex_loader_headless.rb")
        args = ["ruby", "--disable-gems", str(ruby), str(root)]
        if branch_fixture is not None:
            runner = Path(__file__).with_name("kalos_mountain_dex_continue_branch.rb")
            args = ["ruby", "--disable-gems", str(runner), str(root), str(branch_fixture), str(ruby)]
        subprocess.run(args, check=True, timeout=45)
        print("KALOS_MOUNTAIN_LOADER_SOURCE_PINS_OK exact_stock_game=true exact_value_registry=true "
              "auto_multisave_continue_observed=true read_from_file_executed=false")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    verify(parser.parse_args().inputs)
