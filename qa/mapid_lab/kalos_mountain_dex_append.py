"""Compile a detached append using exact inspected Decades Ruby methods."""
import argparse
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zlib

from qa.mapid_lab.kalos_mountain_dex_order import (
    ArrayAndSymbols, certify, check, load_inputs,
)
from server.ruby_marshal import loads

DECADES_BLOBS = {
    "Scripts.rxdata": "0b86c9e18e2cfbda692d6d1ce3c3e5bf178f6c35",
    "pokemon_base_Gen_9_Pack.txt": "ba7d84cf32b051d7c89d27c04621e43d94fd03a8",
}
SECTIONS = {
    "Compiler": 446875,
    "Compiler_CompilePBS": 404551,
    "Player_Pokedex": 459486,
    "MiscPBSData": 829510,
    "Utilities": 705566,
}
DIGESTS = {
    "Compiler": {
        "prepline": "37521edcea68e6d1d7d8c7e92b0d445f73e285ff95b39cee6e302d067e040311",
        "pbCompilerEachPreppedLine": "8d60766947f8df20653073cb2a56bf84fe9fcc6af074b36e72421983e4ce8884",
        "parseSpecies": "496deac4555daa929725954d9a871109ab13165fef6d820d3b23c2f7b28d3610"
    },
    "Compiler_CompilePBS": {
        "compile_regional_dexes": "ef86285582e8214e4246521e88ded4a75ca2f5b5f5189a6d4c0a842218398b65"
    },
    "Player_Pokedex": {
        "initialize": "f1f8198428ad2d5fc6ff3d542967218861f4ce33fb70bcdb6cc7293d65f17f56",
        "clear": "d39068166e43638070783bee4c6cf282c2c187ff0816c1d71812f172adb52682",
        "unlock": "bb44180d0498edfff5fc7b4b9c9677296d3f5194279c12db04a33f209fc2ac48",
        "unlocked?": "c71f6a1015e8a68371b44adf273942249b72d4aeeb75adcbaab550212da487b3",
        "dexes_count": "4676a2292bc48a83b04ad291b1daed558f270a380045c95d9aacc0ec02d4b5c4",
        "refresh_accessible_dexes": "2d29287052a63d4c5b8684e7570e1c4f5f8c1ff2a69453574cd3b09badd888fb",
        "seen_any?": "f805e47d1b35532aa665c2684c664d17f7c38fb9c0939ebb52ed58fb5bdc40bd"
    },
    "MiscPBSData": {
        "pbLoadRegionalDexes": "aaada2290f33239ea44b953450cd03efe856ebb32e21eb26abd604a526609d5c"
    },
    "Utilities": {
        "pbGetRegionalNumber": "ef1c4e9fc015b93541f63852c066a8b4bf25691935a845e0940a5af8828a3540",
        "pbAllRegionalSpecies": "0d726e2102741686615fa9567ad814599ca0ae39dc942606833432d2b363b897"
    }
}


def blob(root, name):
    raw = (root / name).read_bytes()
    check(len(raw) < 2_000_000 and sha1(f"blob {len(raw)}\0".encode("ascii") + raw)
          .hexdigest() == DECADES_BLOBS[name], f"source drift: {name}")
    return raw


def extract(archive):
    scripts = loads(archive)
    check(isinstance(scripts, list) and len(scripts) == 405, "unexpected Scripts archive")
    out = {}
    for section, methods in DIGESTS.items():
        matches = [p for ident, name, p in scripts if name == section.encode("ascii") and ident == SECTIONS[section]]
        check(len(matches) == 1 and isinstance(matches[0], bytes), f"unexpected script section: {section}")
        decomp = zlib.decompressobj()
        script = decomp.decompress(matches[0], 150_000)
        check(decomp.eof and not decomp.unused_data and not decomp.unconsumed_tail,
              f"unexpected compression for {section}")
        s = script.decode("utf-8").replace("\r\n", "\n")
        for name, digest in methods.items():
            pattern = rf"^([ \t]*)def {re.escape(name)}(?=[( \n])[^\n]*\n[\s\S]*?^\1end[ \t]*$"
            candidates = list(re.finditer(pattern, s, re.M))
            check(len(candidates) == 1, f"missing/ambiguous exact method {section}::{name}")
            body = candidates[0].group(0)
            check(sha256(body.encode("utf-8")).hexdigest() == digest,
                  f"inspected exact method drift: {section}::{name}")
            out[name] = body
    return out


def verify(root, output):
    check(not output.exists() and not output.is_symlink(), "use a fresh detached destination")
    inputs = load_inputs(root)
    doc = certify(inputs)
    original = inputs["regional_dexes.dat"]
    old = ArrayAndSymbols(original).decode()
    proposal_index = len(old)
    target = tuple(r["base_symbol"] for r in doc["facts"])
    methods = extract(blob(root, "Scripts.rxdata"))

    symbol_pattern = r"^\[([A-Za-z0-9_]{1,48})\][ \t]*$"
    collection = inputs["pokemon.txt"].decode("utf-8-sig").replace("\r\n", "\n")
    gen9 = blob(root, "pokemon_base_Gen_9_Pack.txt").decode("utf-8-sig").replace("\r\n", "\n")
    names = re.findall(symbol_pattern, collection, re.M) + re.findall(symbol_pattern, gen9, re.M)
    required = {s for row in old for s in row} | set(target)
    check(len(names) == len(set(names)) == 1025 and required == set(names), "species registry differs")
    fragment = f"[{proposal_index}]\n" + "\n".join(target) + "\n"
    check(len(target) == 151 and proposal_index == 35, "unexpected append candidate")

    with tempfile.TemporaryDirectory(prefix="mountain-headless-") as directory:
        tmp = Path(directory)
        (tmp / "compiler.rb").write_text("\n\n".join(
            methods[n] for n in ("prepline", "pbCompilerEachPreppedLine", "parseSpecies", "compile_regional_dexes")
        ) + "\n", encoding="utf-8")
        (tmp / "player.rb").write_text("\n\n".join(
            methods[n] for n in ("initialize", "clear", "unlock", "unlocked?", "dexes_count",
                                 "refresh_accessible_dexes", "seen_any?")
        ) + "\n", encoding="utf-8")
        (tmp / "loader.rb").write_text("\n\n".join(
            methods[n] for n in ("pbLoadRegionalDexes", "pbGetRegionalNumber", "pbAllRegionalSpecies")
        ) + "\n", encoding="utf-8")
        (tmp / "original.txt").write_bytes(inputs["regional_dexes.txt"])
        (tmp / "old-compiled.dat").write_bytes(original)
        (tmp / "fragment.txt").write_text(fragment, encoding="ascii")
        (tmp / "known-species.txt").write_text("\n".join(names) + "\n", encoding="ascii")
        harness = Path(__file__).with_name("kalos_mountain_dex_append_headless.rb")
        subprocess.run(["ruby", "--disable-gems", str(harness), str(tmp)], check=True, timeout=40)
        compiled = (tmp / "candidate.dat").read_bytes()
        result = ArrayAndSymbols(compiled).decode()
        check(result[:proposal_index] == old and result[proposal_index:] == [target],
              "append changed an existing slot or order")
        check(compiled[:3] == b"\x04\x08[" and original[:3] == compiled[:3]
              and original[3] == 40 and compiled[3] == 41
              and compiled[4:len(original)] == original[4:],
              "previous 35 slots not preserved byte for byte")

    output.mkdir()
    (output / "mountain-fragment.QA-only.txt").write_text(fragment, encoding="ascii")
    compiled_path = output / "regional_dexes.QA-only.dat"
    compiled_path.write_bytes(compiled)
    receipt = {
        "status": "detached-exact-decades-compiler-methods-headless-only",
        "append_proposed_index": proposal_index,
        "first_35_slots_byte_identical": True,
        "mountain_entries": len(target),
        "stock_sha256": sha256(original).hexdigest(),
        "candidate_sha256": sha256(compiled).hexdigest(),
        "loader_and_number_lookup_used": "actual pinned Decades method bodies with an in-memory captured array",
        "scope": "headless with postulated Graphics and engine facades; not installed",
        "native_compiler_method": {"section": SECTIONS["Compiler_CompilePBS"], "hashes": DIGESTS},
        "fresh_national_storage_index": 36,
        "old_national_storage_index": 35,
        "old_unlock_alias_risk_proven_in_memory": True,
        "consumer_migrated": False,
        "installed": False,
        "no_live_slot_claim": True,
    }
    (output / "headless-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print("KALOS_MOUNTAIN_APPEND_HEADLESS_OK old_slots=35 old_bytes_unchanged=true "
          "candidate_index=35 entries=151 old_national_index=35 fresh_national_index=36 "
          "installed=false consumer_migrated=false")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    verify(args.input, args.output)
