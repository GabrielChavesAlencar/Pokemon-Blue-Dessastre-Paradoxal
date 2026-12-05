"""Prove Factory-only provisional partner back aliases on an owned Actions scratch tree."""
import argparse
from hashlib import sha1, sha256
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from check_walking_fallback import DONOR, require, rgba_rows

STOCK = {
    "BLUE_KALOS_FACTORY_ALLY_M": ("POKEMONTRAINER_Red_back.png", "d0f5e22f9443640dc4d7faf35722f4693a6ed846", 6670),
    "BLUE_KALOS_FACTORY_ALLY_F": ("POKEMONTRAINER_Leaf_back.png", "729b6b27689f0d78dce9a0ca83cfe21002ed5394", 6593),
}
REPO = "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal"
REF = "refs/heads/qa/kalos-k05-ambrette-restore-context"
MARKER = b"BLUE_KALOS_FACTORY_QA_SCRATCH_ONLY\n"


def inspect(donor, kind):
    require(kind == "factory_partner_battle_back", "wrong Factory visual asset type")
    folder = donor/"Graphics/Trainers"
    candidates = {}
    for ally, (name, blob, size) in STOCK.items():
        p = folder/name
        for q in (donor, folder.parent, folder, p):
            require(not q.is_symlink(),"redirected stock file")
        require(p.is_file() and p.stat().st_size == size,"unexpected battle asset size")
        raw = p.read_bytes()
        require(sha1(f"blob {size}\0".encode()+raw).hexdigest() == blob,"wrong stock battle bitmap")
        rows = rgba_rows(raw,800,160)
        frames = [b"".join(row[i*640:(i+1)*640] for row in rows)[3::4] for i in range(5)]
        require(len(set(frames)) == 5 and all(any(frame) and 0 in frame for frame in frames),
                "missing idle/throw frame or transparency")
        candidates[ally+"_back.png"] = raw
    return candidates


def stage(donor, scratch):
    require(os.getenv("GITHUB_ACTIONS") == "true" and os.getenv("RUNNER_ENVIRONMENT") == "github-hosted" and
            os.getenv("GITHUB_REPOSITORY") == REPO and os.getenv("GITHUB_REF") == REF,
            "Factory fixture is restricted to hosted QA")
    temp = Path(os.environ["RUNNER_TEMP"]).resolve(strict=True)
    require(scratch.is_absolute() and scratch.parent == temp and scratch.name.startswith("kalos-factory-qa-") and
            scratch == scratch.resolve(strict=True) and not scratch.is_symlink(),"foreign QA path")
    not_wrong_donor(donor)
    marker = scratch/"factory-qa.owner"
    require(not marker.is_symlink() and marker.is_file() and marker.read_bytes() == MARKER,
            "not the owned Factory scratch fixture")
    require(set(p.name for p in scratch.iterdir()) == {"factory-qa.owner","Graphics"} and
            set(p.name for p in (scratch/"Graphics").iterdir()) == {"Trainers"}, "unexpected scratch content")
    out = scratch/"Graphics/Trainers"
    for part in (out.parent,out):
        require(part.is_dir() and not part.is_symlink(),"redirected QA asset directory")
    candidates = inspect(donor,"factory_partner_battle_back")
    for name in candidates:
        require(not os.path.lexists(out/name), "an exact or prior bitmap already exists")
    require(not any(out.iterdir()), "never stage to a game or nonempty assets directory")
    created = []
    try:
        for name, raw in candidates.items():
            with (out/name).open("xb") as f:
                created.append(out/name)
                f.write(raw)
        for name, raw in candidates.items():
            require((out/name).read_bytes() == raw, "alias bitmap drift")
    except (OSError,ValueError):
        for path in created:
            path.unlink(missing_ok=True)
        raise
    return {name:sha256(raw).hexdigest() for name,raw in candidates.items()}


def not_wrong_donor(donor):
    head = subprocess.check_output(["git","-C",str(donor),"rev-parse","HEAD"],text=True).strip()
    require(head == DONOR,"wrong donor checkout")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("donor",type=Path)
    donor = ap.parse_args().donor.absolute()
    not_wrong_donor(donor)
    try:
        inspect(donor,"walking")
    except ValueError as err:
        require(str(err) == "wrong Factory visual asset type","unexpected cross-type refusal")
    else:
        raise ValueError("Factory back asset accepted as walking")
    with TemporaryDirectory(prefix="kalos-factory-qa-",dir=os.environ["RUNNER_TEMP"]) as tmp:
        scratch = Path(tmp)
        out = scratch/"Graphics/Trainers"
        out.mkdir(parents=True)
        (scratch/"factory-qa.owner").write_bytes(MARKER)
        exact = out/"BLUE_KALOS_FACTORY_ALLY_F_back.png"
        marker = b"synthetic existing exact file, must not replace"
        exact.write_bytes(marker)
        try:
            stage(donor,scratch)
        except ValueError as err:
            require(str(err) == "an exact or prior bitmap already exists","unexpected collision refusal")
        else:
            raise ValueError("Factory fixture overwrote exact asset")
        require(exact.read_bytes() == marker and list(out.iterdir()) == [exact],"collision changed the fixture")
        exact.unlink()
        for name, digest in sorted(stage(donor,scratch).items()):
            print(f"KALOS_FACTORY_QA_BACK_ALIAS {name} grid=5x1 frame=160x160 sha256={digest}")
    print("KALOS_FACTORY_QA_PROVISIONAL_KANTO_BACKS_OK aliases=2 throw_frames=5 exact_not_overwritten=1 "
          "wrong_type_denied=1 identity_changed=0 installed=0 native_battle=0")


if __name__ == "__main__":
    main()
