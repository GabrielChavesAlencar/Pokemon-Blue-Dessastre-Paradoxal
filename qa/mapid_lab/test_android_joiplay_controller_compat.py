"""Isolated archive and Ruby checks for the actual POCO Set Controls failure."""
from pathlib import Path
import subprocess
import tempfile
from unittest import TestCase
import zlib

from qa.mapid_lab.android_integrated_script_bridge import entries
from qa.mapid_lab.android_joiplay_controller_compat import FIX, MARKER, patch_archive
from scripts.android.early_input import EARLY_BOOTSTRAP
from scripts.regions.stage import serialize


class ControllerCompatibility(TestCase):
    def test_analog_is_neutral_only_for_missing_methods_on_mobile(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"Data").mkdir()
            (root/"test.rb").write_bytes(b"""
module Input
  module Controller
    def self.axes_right; [0.5, -0.25]; end
    def self.triggerex?(index); index==11; end
  end
end
"""+FIX+b"""
c=Input::Controller
raise "native controls changed" unless c.axes_right==[0.5,-0.25] && c.triggerex?(11)
if File.file?('Data/blue-mobile.txt')
  raise "left analog not neutral" unless c.axes_left==[0,0]
  raise "triggers not neutral" unless c.axes_trigger==[0,0]
  c.axes_left[0]=1
  raise "shared mutable neutral value" unless c.axes_left==[0,0]
else
  raise "desktop changed" if c.respond_to?(:axes_left) || c.respond_to?(:axes_trigger)
end
""")
            subprocess.run(["ruby","test.rb"],cwd=root,check=True,timeout=10)
            (root/"Data/blue-mobile.txt").write_bytes(b"test")
            subprocess.run(["ruby","test.rb"],cwd=root,check=True,timeout=10)
            (root/"test.rb").write_bytes(b"module Input; end\n"+FIX+b"\nraise if defined?(Input::Controller)\n")
            subprocess.run(["ruby","test.rb"],cwd=root,check=True,timeout=10)

    def test_only_input_changes_and_exact_repeat(self):
        early=EARLY_BOOTSTRAP.encode()
        raw=serialize([[1,b"Input",zlib.compress(early+b"x=1\n")],
                       [2,b"Main",zlib.compress(b"# exact Main\n")]])
        patched=patch_archive(raw)
        self.assertEqual(entries(patched)[0][2],early+FIX+b"x=1\n")
        self.assertEqual(entries(raw)[1],entries(patched)[1])
        self.assertEqual(patch_archive(patched),patched)
        alien=serialize([[1,b"Input",zlib.compress(early+b"x=1\n"+MARKER)],
                         [2,b"Main",zlib.compress(b"# exact Main\n")]])
        with self.assertRaises(ValueError):
            patch_archive(alien)

    def test_candidate_ordinary_archive_binds_stock_only(self):
        from qa.mapid_lab.android_integrated_compile_receipt import record
        from qa.mapid_lab.android_integrated_postcompile_plan import approved_normal
        source=b"x=1\n"
        main=zlib.compress(b"    Game.set_up_system\n")
        original=serialize([[1,b"Input",zlib.compress(source)],[2,b"Main",main]])
        before=serialize([[1,b"Input",zlib.compress(EARLY_BOOTSTRAP.encode()+source)],
                          [2,b"Main",main]])
        fixed=patch_archive(before)
        self.assertEqual(approved_normal(original,before),record(before))
        self.assertEqual(approved_normal(original,fixed),record(fixed))
        foreign=serialize([[1,b"Input",zlib.compress(EARLY_BOOTSTRAP.encode()+FIX+b"x=2\n")],
                           [2,b"Main",main]])
        with self.assertRaises(ValueError):
            approved_normal(original,foreign)
