import os
from pathlib import Path
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from qa.unified_campaign import johto_author_geometry as geometry
from qa.unified_campaign import johto_author_source as source


class WindowsArchiveTests(unittest.TestCase):
    def setup_path(self, root, name, body):
        output=root/name
        output.parent.mkdir(parents=True,exist_ok=True)
        output.write_bytes(body)
        return output

    def test_selection_rejects_case_duplicate_traversal_exec_and_no_files(self):
        name=geometry.ROOT+"/Data/Map079.rxdata"
        for members in ([name,name],[],[name.upper()],[geometry.ROOT+"/../Game.exe"],
                        [geometry.ROOT+"/Game.exe"],[geometry.ROOT+"/Data/Map001.rxdata"]):
            with self.subTest(members=members), self.assertRaises(source.SourceError):
                geometry.whitelisted(members)

    def test_windows_backend_explicit_7zip_no_system_tar(self):
        with tempfile.TemporaryDirectory() as t:
            exe=self.setup_path(Path(t),"7-Zip/7z.exe",b"mock")
            nt=SimpleNamespace(name="nt",environ={"ProgramFiles":t})
            with patch.object(geometry,"os",nt), patch.object(geometry,"sevenzip_reader") as runner:
                geometry.tar_reader(Path("verified.7z"),[geometry.PBS_CONNECTIONS])
            runner.assert_called_once_with(exe,Path("verified.7z"),[geometry.PBS_CONNECTIONS])
        with patch.object(geometry,"os",SimpleNamespace(name="nt",environ={})):
            with self.assertRaisesRegex(source.SourceError,"7-Zip em Program Files"):
                geometry.tar_reader(Path("verified.7z"),[geometry.PBS_CONNECTIONS])

    def test_7zip_whitelist_uses_full_paths_and_explicit_list_order(self):
        rows=list(geometry.reviewed())
        # Exercise Unicode-safe list encoding and paths with spaces from the real archive.
        selected=[geometry.PBS_CONNECTIONS,geometry.ROOT+"/"+rows[0],geometry.ROOT+"/"+rows[-1]]
        with tempfile.TemporaryDirectory(prefix="johto with spaces ") as t:
            pinned=Path(t)/"source.7z"
            def extraction(args, backend):
                self.assertEqual(args[0],"7z")
                self.assertEqual(args[1],"x")
                self.assertIn("-spd",args)
                self.assertIn("-ssc",args)
                self.assertIn("-scsUTF-8",args)
                self.assertNotIn("-so",args)
                self.assertEqual(backend,"7-Zip")
                list_path=Path(args[-1][1:])
                self.assertEqual(list_path.read_text(encoding="utf-8").splitlines(),
                                 [str(Path(name)) for name in selected])
                path=Path(next(a[2:] for a in args if a.startswith("-o")))
                for i,name in reversed(list(enumerate(selected))):
                    self.setup_path(path,name,bytes([65+i]))
            with patch.object(geometry.source,"cached",return_value=pinned), \
                    patch.object(geometry,"run_extractor",side_effect=extraction):
                self.assertEqual(geometry.sevenzip_reader("7z",pinned,selected),b"ABC")
            self.assertFalse(list(Path(t).iterdir()))

    def test_output_refuses_missing_extra_or_link(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            name=geometry.ROOT+"/Data/Map079.rxdata"
            with self.assertRaisesRegex(source.SourceError,"membro exato"):
                geometry.exact_extracted_stream(root,[name])
            actual=self.setup_path(root,name,b"map")
            extra=self.setup_path(root,geometry.ROOT+"/Data/Map080.rxdata",b"not requested")
            with self.assertRaisesRegex(source.SourceError,"não autorizado"):
                geometry.exact_extracted_stream(root,[name])
            extra.unlink()
            self.assertEqual(geometry.exact_extracted_stream(root,[name]),b"map")
            actual.rename(extra)
            try:
                os.link(extra,actual)
            except OSError:
                return
            with self.assertRaisesRegex(source.SourceError,"não autorizado"):
                geometry.exact_extracted_stream(root,[name])

    def test_nonzero_stderr_and_timeout_are_actionable(self):
        old=subprocess.CompletedProcess(["7z"],2,b"summary",b"Unable to open archive\n")
        with patch.object(geometry.subprocess,"run",return_value=old):
            with self.assertRaisesRegex(source.SourceError,"7-Zip.+código 2.+Unable to open archive"):
                geometry.run_extractor(["7z","x","omitted"],"7-Zip")
        with patch.object(geometry.subprocess,"run",
                          side_effect=subprocess.TimeoutExpired(["7z"],90)):
            with self.assertRaisesRegex(source.SourceError,"90 segundos"):
                geometry.run_extractor(["7z","x","omitted"],"7-Zip")


if __name__=="__main__":
    unittest.main()
