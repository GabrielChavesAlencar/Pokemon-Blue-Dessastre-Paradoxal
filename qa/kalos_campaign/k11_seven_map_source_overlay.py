"""QA-only seven-map K11 composition with verified Kanto role-7 member bytes."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from types import MappingProxyType
import unittest

from k11_chamber_draft import DESIGN, EXPECTED, MEMBERS, PINS, candidate, require, verify_collision
from k11_sealed_roundtrip import OBSERVATION, compile_sealed
import kalos_opening_bundle as bundle
from kalos_opening_story_events import MARKERS
from server.ruby_marshal import loads
from stage import serialize

PARENTS = ("LYSANDRE_RECEPCAO", "LYSANDRE_B1", "LYSANDRE_B2", "LYSANDRE_B3",
           "HQ_FLARE_ENTRADA", "HQ_FLARE_PERIMETRO")
CHAMBER = "K11_CAMARA_SELADA_QA"  # Symbol only. Not a registry key or a filename.
PERIMETER = PARENTS[-1]
SOURCE_ARCHIVE = (155411292, "48883c8217bcd9e7fa1b9446bddaa9db5f9715a7ba73ac02785b6660769e2683")


def digest(raw):
    return sha256(raw).hexdigest()


def identity(file):
    sha = sha256()
    with file.open("rb") as io:
        for block in iter(lambda: io.read(2 ** 20), b""):
            sha.update(block)
    return file.stat().st_size, sha.hexdigest()


def extract_verified_members(archive, destination):
    manifest = json.loads(PINS.read_text(encoding="utf-8"))["frlg_archive"]
    require((manifest["size"], manifest["sha256"]) == SOURCE_ARCHIVE and not archive.is_symlink()
            and identity(archive) == SOURCE_ARCHIVE, "FRLG archive does not match the exact author recipe")
    seven = shutil.which("7z") or shutil.which("7zz")
    require(seven is not None, "7-Zip unavailable")
    for member in MEMBERS:
        # -so reads bytes only. Do not extract archive paths, scripts or executables.
        raw = subprocess.run([seven, "x", "-so", "-bd", "-spd", "--", str(archive),
                              f"Essentials FRLG/{member}"], check=True, capture_output=True,
                             timeout=90).stdout
        require((len(raw), digest(raw)) == EXPECTED[member], f"unverified extracted member {member}")
        target = destination / member
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as io:
            io.write(raw)


def real_base(root):
    design = json.loads(DESIGN.read_text(encoding="utf-8"))
    terrain, floor, _ = candidate(design)
    require(verify_collision(root, terrain, floor) == 64, "authentic Kanto collision mismatch")
    # Read-only layout recipe. We serialize only the six explicit K11 interiors.
    layouts = bundle.opening_layouts(flare_hq_mode=True)
    require(CHAMBER not in layouts, "chamber already mounted by the source generator")
    sheets = loads((root / MEMBERS[1]).read_bytes())
    sheet = bundle.read_sheet(root, {"7": 7}, sheets, layouts[PERIMETER])
    base = {}
    for name in PARENTS:
        spec = layouts[name]
        require(spec["kanto_map_role"] == "7", f"wrong real palette for {name}")
        obj, dry = bundle.native_map(spec, sheet)
        ports = bundle.ports_for(name, layouts, dry)
        require(all(p["target"] != CHAMBER for p in ports), "parent already has a chamber link")
        if name == "LYSANDRE_RECEPCAO":
            bundle.lysandre_entry.bind(obj, name, dry, ports, MARKERS[0])
        bundle.lysandre_wings.bind(obj, name, dry, ports, MARKERS[0])
        bundle.flare_hq.bind(obj, name, dry, ports, MARKERS[0])
        if name == PERIMETER:
            require((12, 3) not in dry and (12, 4) in dry and
                    spec["landmarks"]["fronteira_interna_selada"] == (12, 3),
                    "perimeter's native boundary must stay physically blocked")
            require([(p["event"], p["target"]) for p in ports] == [(1, "HQ_FLARE_ENTRADA")],
                    "perimeter's existing symbolic egress is not exact")
        base[name] = serialize(obj, bundle.EVENT_CLASSES)
    return MappingProxyType(base)


def validate_overlay(base, staged):
    require(tuple(base) == PARENTS and set(staged) == {*PARENTS, CHAMBER},
            "overlay scope is not six retained source maps plus one symbolic chamber")
    require(all(base[key] == staged[key] for key in PARENTS), "overlay changed an existing map byte")
    require(all(not any(op.attrs["@code"] == 201 for event in loads(raw).attrs["@events"].values()
                        for page in event.attrs["@pages"] for op in page.attrs["@list"])
                for raw in staged.values()), "native transfer present in detached pack")
    parent = loads(staged[PERIMETER])
    sealed = parent.attrs["@events"][4303]
    require((sealed.attrs["@x"], sealed.attrs["@y"], sealed.attrs["@name"]) == (12, 4, b"HQ_DEEP_SEAL") and
            [list(op.attrs["@parameters"]) for op in sealed.attrs["@pages"][0].attrs["@list"]
             if op.attrs["@code"] == 355] == [[b"BlueKalosFlareHQ.deep_seal"]],
            "authoritative event 4303 was changed")
    expected, _ = compile_sealed(json.loads(DESIGN.read_text(encoding="utf-8")),
                                json.loads(OBSERVATION.read_text(encoding="utf-8")))
    require(staged[CHAMBER] == expected, "detached chamber bytes do not match the sealed authorial build")


def overlay(base):
    blob, report = compile_sealed(json.loads(DESIGN.read_text(encoding="utf-8")),
                                  json.loads(OBSERVATION.read_text(encoding="utf-8")))
    staged = MappingProxyType({**base, CHAMBER: blob})
    validate_overlay(base, staged)
    detached_rollback = {name: data for name, data in staged.items() if name != CHAMBER}
    require(detached_rollback == base, "detached rollback did not restore the exact baseline")
    return staged, {**report, "maps": len(staged), "retained_byte_identical": len(base),
                    "rollback_byte_identical": True, "chamber_sha256": digest(blob),
                    "parent_sha256": digest(base[PERIMETER]), "perimeter_seal": "4303_unchanged",
                    "provider": "Kanto Map007 / Interior general",
                    "map_files_written": 0, "atlas_applied": False}


class AssemblyTests(unittest.TestCase):
    base = None

    def test_seven_maps_real_source_and_reversible(self):
        stage, result = overlay(self.base)
        self.assertEqual((result["maps"], result["retained_byte_identical"]), (7, 6))
        self.assertEqual((result["floor"], result["approach_steps"]), (63, 7))
        self.assertTrue(result["rollback_byte_identical"])
        self.assertIsNone(result["map_id"])
        self.assertEqual(tuple(self.base), PARENTS)
        self.assertEqual(tuple(stage), (*PARENTS, CHAMBER))

    def test_reject_overwrite_of_parent(self):
        stage, _ = overlay(self.base)
        bad = dict(stage)
        bad[PERIMETER] = bytes(len(bad[PERIMETER]))
        with self.assertRaisesRegex(ValueError, "changed an existing map byte"):
            validate_overlay(self.base, bad)

    def test_reject_numeric_chamber(self):
        stage, _ = overlay(self.base)
        bad = dict(stage)
        bad["5165"] = bad.pop(CHAMBER)
        with self.assertRaisesRegex(ValueError, "scope"):
            validate_overlay(self.base, bad)

    def test_reject_chamber_deviation(self):
        stage, _ = overlay(self.base)
        bad = dict(stage)
        chamber = deepcopy(loads(bad[CHAMBER]))
        chamber.attrs["@autoplay_bgm"] = True
        bad[CHAMBER] = serialize(chamber)
        with self.assertRaisesRegex(ValueError, "sealed authorial build"):
            validate_overlay(self.base, bad)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    cli = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="k11-role7-extract-") as tmp:
        dest = Path(tmp).resolve()
        extract_verified_members(cli.archive.absolute(), dest)
        AssemblyTests.base = real_base(dest)
        result = unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(AssemblyTests)
        )
        require(result.wasSuccessful() and result.testsRun == 4, "K11 seven-map assembly checks failed")
        _, evidence = overlay(AssemblyTests.base)
    print("KALOS_K11_SEVEN_MAP_SOURCE_OVERLAY_OK " + json.dumps(evidence, sort_keys=True))
