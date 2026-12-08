"""Pin exact verifier overlays and exercise imports without executing Android."""
import base64
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from qa.mapid_lab import android_regional_verifier_qa_bundle as bundle


class AndroidVerifierQABundle(unittest.TestCase):
    def test_rebuild_is_reproducible_and_only_replaces_pinned_modules(self):
        baseline = bundle.BASELINE.read_bytes()
        orig = bundle.patch_assignment(baseline.decode("utf-8"))[1]
        raw = bundle.from_repo()
        next_table = bundle.patch_assignment(raw.decode("utf-8"))[1]
        self.assertEqual(bundle.from_repo(), raw)
        self.assertEqual(set(next_table) - set(orig), {name + ".py" for name in bundle.ADDITIONAL})
        for name, value in orig.items():
            if name not in bundle.PINS:
                self.assertEqual(next_table[name], value)
        for name, digest in bundle.PINS.items():
            self.assertEqual(next_table[name][0], digest)
            self.assertEqual(base64.b64decode(next_table[name][1], validate=True),
                             (bundle.ROOT / "qa/mapid_lab" / name).read_bytes())

    def test_modified_verifier_and_module_are_refused(self):
        baseline = bundle.BASELINE.read_bytes()
        modules = {n: (bundle.ROOT / "qa/mapid_lab" / n).read_bytes() for n in bundle.PINS}
        with self.assertRaisesRegex(ValueError, "baseline verifier changed"):
            bundle.compose(baseline + b"\n", modules)
        n = next(iter(modules))
        modules[n] += b"\n"
        with self.assertRaisesRegex(ValueError, "patched module digest differs"):
            bundle.compose(baseline, modules)

    def test_loader_resolves_all_pins_without_launching_main(self):
        with TemporaryDirectory() as td:
            root = Path(td)
            generated = root/"verify-fixture.py"
            generated.write_bytes(bundle.from_repo())
            ns = runpy.run_path(str(generated), run_name="mapid_qa_inspect_only")
            ov = root/"overlay"
            ns["materialize_patch"](ov)
            runner = ns["RUNNER"]
            anchor = "\ndef repair("
            self.assertEqual(runner.count(anchor), 1)
            # Only run the import/selection prefix. Do not call repair or main.
            probe = runner.split(anchor, 1)[0]
            for name in bundle.PINS:
                probe += ('\nassert Path(sys.modules["qa.mapid_lab.' + name[:-3] +
                          '"].__file__).resolve() == patch_root / "' + name + '"')
            subprocess.run([sys.executable,"-I","-B","-c",probe,str(ov),str(bundle.ROOT),ns["PINNED_REVISION"]],
                           cwd=root, check=True, timeout=30)


if __name__ == "__main__":
    unittest.main()
