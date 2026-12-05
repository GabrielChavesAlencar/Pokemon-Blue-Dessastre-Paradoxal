"""Linux synthetic-only guard tests: no real game, runtime, or installer."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from qa.kalos_r12_corridor import check_physical_991_read_only as qa


class Strict(unittest.TestCase):
    def test_external_pin_precedes_full_verifier(self):
        self.assertEqual(qa.REV,"373fccf77f6ee08d6aec00f288531dec65a9e0f5")
        self.assertEqual(qa.PIN,"64580e0677cb6728d72f8b787e7f18d948224ac2c25a3bd5428e4eacdf726ce1")
        with TemporaryDirectory() as d:
            folder = Path(d)
            (folder / "manifest.json").write_bytes(b"not the historical manifest")
            verifier = SimpleNamespace(all_parents=lambda p:p, plain=lambda p:p,
                                       verify=lambda *_: self.fail("Verifier reached on pin mismatch"))
            with self.assertRaisesRegex(ValueError,"no map inspected"):
                qa.verify_parent(verifier,folder)

    def graph(self):
        index = {i: None for i in range(1,5001)}
        rows = [list(r) for r in sorted(qa.SEAMS)] + [[i,"N",0,i+1,"S",0] for i in range(1,108)]
        return rows,index

    def test_prologue_seams_and_owned_endpoints(self):
        rows,index = self.graph()
        qa.audit_graph(rows,index)
        rows[-1][3] = 9999
        with self.assertRaisesRegex(ValueError,"endpoint"):
            qa.audit_graph(rows,index)

    def test_kalos_neighbor_even_outside_selected_refused(self):
        rows,index = self.graph()
        rows[-1][3] = 5000
        with self.assertRaisesRegex(ValueError,"touches Kalos"):
            qa.audit_graph(rows,index)

    def test_seam_scope_and_count(self):
        rows,index = self.graph()
        with self.assertRaisesRegex(ValueError,"count"):
            qa.audit_graph(rows[:-1],index)
        rows[0] = rows[-1]
        with self.assertRaisesRegex(ValueError,"seam"):
            qa.audit_graph(rows,index)

    def test_immutable_branch_workflow_has_no_native_or_upload_route(self):
        s=Path(".github/workflows/kalos-r12-991-read-only.yml").read_text()
        self.assertIn("  workflow_call:",s)
        self.assertIn(qa.REV,s)
        self.assertIn("da481ea07189faf0e3402e71581f11a9e2cfc9ae",s)
        self.assertIn("Kalos R12 physical 991 rejected manifest diagnostic",s)
        self.assertNotIn("  push:",s)
        self.assertNotIn("  workflow_dispatch:",s)
        self.assertNotIn("upload-artifact",s)
        self.assertNotIn("--play",s)
        self.assertIn("            /scripts/mapid_windows/BlueMapIDLabWindow.cs",s)
        self.assertIn("Resolve-Path pinned-recipe/scripts/mapid_windows/BlueMapIDLabWindow.cs",s)
        self.assertIn('& $csc @argsCsc "$setup" "$window"',s)
        self.assertNotIn("$env:GITHUB_REF =",s)
        self.assertNotIn("verify_mapid_physical_exe.py",s)
        self.assertEqual(s.count("runs-on: windows-2022"),1)


if __name__ == "__main__":
    unittest.main()
