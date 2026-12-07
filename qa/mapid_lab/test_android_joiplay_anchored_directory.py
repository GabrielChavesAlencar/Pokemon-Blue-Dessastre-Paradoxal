from pathlib import Path
import subprocess
import tempfile
from unittest import TestCase
import zlib

from qa.mapid_lab.android_integrated_compile_boundary import PREFIX, REQUEST
from qa.mapid_lab.android_integrated_compile_handoff import HANDOFF
from qa.mapid_lab.android_integrated_script_bridge import entries
from qa.mapid_lab.android_joiplay_anchored_directory import rebind_exact_archive, ruby_identity
from scripts.official_rules.prepare_restore import dump


class AnchoredDirectory(TestCase):
    def test_same_files_pass_and_identical_bytes_at_another_tree_do_not(self):
        nonce="a"*32
        with tempfile.TemporaryDirectory() as spec:
            base=Path(spec).resolve()
            download=base/"Download"
            root=download/(PREFIX+nonce)
            wrong=base/"other"/(PREFIX+nonce)
            for path in (root,wrong):
                (path/"Data").mkdir(parents=True)
                (path/REQUEST).write_bytes(b"same request")
                (path/HANDOFF).write_bytes(b"same marker")
            code="puts "+ruby_identity(nonce,download)
            def read(cwd):
                return subprocess.check_output(["ruby","-e",code],cwd=cwd,timeout=5,text=True).strip()
            self.assertEqual(read(root),"true")
            self.assertEqual(read(wrong),"false")
            (root/HANDOFF).unlink()
            self.assertEqual(read(root),"false")
            (root/HANDOFF).symlink_to(wrong/HANDOFF)
            self.assertEqual(read(root),"false")

    def test_preserves_exact_non_path_controls_and_refuses_partial_archive(self):
        nonce="a"*32
        line=('File.file?("'+REQUEST+'") && File.binread("'+REQUEST+'") == "scope" && '
              'File.basename(Dir.pwd) == "'+PREFIX+nonce+'" && android_mapid_verified_handoff\n')
        original=("# MOBILE_MAPID_ISOLATED_COMPILE\n"+line+line).encode()
        def raw(body):
            return b"\x04\x08"+dump([[0,b"Input",zlib.compress(b"# unchanged")],[1,b"Main",zlib.compress(body)]])
        compiled=raw(original)
        new=rebind_exact_archive(compiled,nonce)
        self.assertEqual(entries(compiled)[0],entries(new)[0])
        self.assertEqual(entries(new)[1][2].count(b"File.identical?"),2)
        with self.assertRaises(ValueError):
            rebind_exact_archive(raw(line.encode()),nonce)
