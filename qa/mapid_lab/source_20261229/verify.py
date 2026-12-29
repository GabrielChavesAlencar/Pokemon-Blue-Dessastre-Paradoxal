"""Check the public development source only. Never load the game or write files."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re

HERE = Path(__file__).resolve().parent
ABS = re.compile(r"(?i)(?:[A-Z]:[\\/]+(?:Users|Program Files|Windows|Temp|Downloads)[\\/]+|/(?:home|Users|mnt/data|sdcard|storage/emulated|data/local/tmp)/)")
IDENT = re.compile(r"(?i)\bcagab\b|\bGabrielChavesAlencar\b|Gabriel Chaves Alencar")
EMAIL = re.compile(r"[\"\'][A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}[\"\']")
CRED = re.compile(r"(?i)(?:github_pat_[A-Za-z0-9_]+|gh[pousr]_[A-Za-z0-9]{12,}|sk-[A-Za-z0-9]{20,}|access[_-]?token\s*=\s*[\"\']|password\s*=\s*[\"\']|api[_-]?key\s*=\s*[\"\'])")
DEVICE = re.compile(r"(?i)(?:device_serial|android_serial|phone_root|device_id)\s*(?:=>|:|=)\s*[\"\'][^\"\']*[\"\']")
PROOF = re.compile(r"(?i)(?:[\"\']?\b[A-Za-z0-9_]*(?:receipt|proof|qa_log|runtime_log|result|checkpoint|approval|ledger|restore[d]?|source_scan|source_manifest|fixture|save|userdata)[A-Za-z0-9_]*(?:sha(?:256)?|hash)\b[\"\']?\s*(?:=>|:|=)\s*[\"\'][a-f0-9]{40,64}[\"\'])")
HEX = re.compile(r"(?i)(?<![0-9a-f])[0-9a-f]{40,64}(?![0-9a-f])")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def safe_text(path, reference=False):
    text = path.read_bytes().decode("utf-8-sig")
    for rule in (ABS, IDENT, EMAIL, CRED, DEVICE, PROOF):
        require(not rule.search(text), "Private pattern: " + path.name)
    if reference:
        require(text.startswith("REFERENCIA SANITIZADA - NAO EXECUTAR / NAO INSTALAR"), "Reference guard")
        require(not HEX.search(text), "Private reference fingerprint")
    return text


def verify():
    manifests = json.loads((HERE / "sha256.json").read_text(encoding="utf-8-sig"))
    require(len(manifests) == 252, "Incomplete development sources")
    actual = {}
    for base in (HERE / "src", HERE / "reference"):
        for f in base.rglob("*"):
            require(not f.is_symlink(), "Symlink not allowed")
            if not f.is_file():
                continue
            rel = f.relative_to(HERE).as_posix()
            parts = PurePosixPath(rel).parts
            require(".." not in parts and "UserData" not in parts and ":" not in rel, "Unsafe path")
            is_ref = base.name == "reference"
            require((is_ref and f.suffix == ".txt") or (not is_ref and f.suffix in (".rb", ".json")), "Non-source file")
            safe_text(f, is_ref)
            if f.suffix == ".json":
                json.loads(f.read_bytes())
            actual[rel] = sha256(f.read_bytes()).hexdigest()
    p = HERE / "source-index.json"
    index = json.loads(safe_text(p))
    actual["source-index.json"] = sha256(p.read_bytes()).hexdigest()
    require(actual == manifests, "Source manifest drift")
    inventory = index["sources"]
    kinds = Counter(row["classification"] for row in inventory)
    require(dict(kinds) == index["content_counts"], "Inventory count mismatch")
    for row in inventory:
        kind = row["classification"]
        if kind == "withheld":
            require("public_path" not in row, "Withheld file copied")
        else:
            require(row["public_path"] in actual, "Unlisted file")
    # Verify directly published field rows, not the aggregate claims.
    field = HERE / "src/Data/blue-paldea-integrated-qa/PaldeaL6FieldG28.rb"
    rows = re.findall(r"(?m)^\s*\[(\d{6}),(\d+),(\d+),:(\w+),(\d+),", safe_text(field))
    require(len(rows) == 2202 and len({r[0] for r in rows}) == len({(r[1], r[2]) for r in rows}) == 2202, "Paldea field row identity")
    ground_ids = []
    for n in (20, 38):
        path = HERE / f"src/Data/blue-galar-post-g5/Ground{n}SourceData.rb"
        ids = re.findall(r'"id"\s*=>\s*"((?:sword|shield):[^\"]+)"', safe_text(path))
        require(len(ids) == len(set(ids)) == n, f"Ground{n} table IDs")
        ground_ids += ids
    require(len(set(ground_ids)) == 58, "Ground table overlap")
    scope = index["validated_scope"]
    require(scope["galar_encounter_tables"] == 908 and scope["paldea_programmed"] == 2264 and scope["paldea_field_rows_native"] + scope["paldea_other_existing_points"] == 2264, "Declared local integration scope")
    seam = safe_text(HERE / "src/integration/MapIDHoennLittlerootSeam.rb")
    audio = safe_text(HERE / "src/Data/MapIDHoennBirchAudio.rb")
    require("MapIDHoennLittlerootSeam" in seam and "MapIDHoennBirchAudio" in audio and "Blue_Hoenn_Emerald_Wild.ogg" in audio, "Hoenn source modules")
    hscope = scope["hoenn"]
    require(hscope["seam_checks"] == 17 and hscope["reciprocal_crossings"] == 2 and hscope["renderer_visual_observations"] == 3 and hscope["native_wild_battle_music_resolver"] is True and hscope["combat_replay"] is False, "Declared Hoenn scope")
    print(f"PASS: {len(actual)} public source/index hashes; {dict(kinds)}; 2202 unique Paldea rows; 58 unique new Galar table IDs. No game execution.")


if __name__ == "__main__":
    verify()
