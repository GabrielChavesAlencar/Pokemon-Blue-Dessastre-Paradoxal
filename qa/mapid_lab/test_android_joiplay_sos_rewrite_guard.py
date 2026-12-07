from pathlib import Path
import subprocess
import tempfile
from unittest import TestCase

from qa.mapid_lab.android_joiplay_sos_rewrite_guard import (
    GUARD, scoped_compiler_guard, validate_same_conditional_rewrite,
)
from qa.mapid_lab.android_integrated_compile_boundary import REQUEST


class SosRewriteGuard(TestCase):
    def test_guard_leaves_other_properties_and_non_android_compile_alone(self):
        raw=b"""
module FileLineData
  def self.setSection(a,b,c); puts b; end
end
def modify_pbs_file_contents_before_compiling(plugin)
  section_name = 'SLOWPOKE'
  contents = {}
  ['ConditionalSOS','CallRate'].each do |key|
                FileLineData.setSection(section_name, key, contents[key])
  end
end
def self.register; end
modify_pbs_file_contents_before_compiling('[DBK] SOS Battles')
modify_pbs_file_contents_before_compiling('[DBK] Other')
"""
        patched=scoped_compiler_guard(raw)
        self.assertEqual(patched.count(GUARD),1)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            (p/"patch.rb").write_bytes(patched)
            def run():
                return subprocess.check_output(["ruby","patch.rb"],cwd=p,text=True,timeout=10).splitlines()
            self.assertEqual(run(),["ConditionalSOS","CallRate"]*2)
            (p/REQUEST).parent.mkdir()
            (p/REQUEST).write_bytes(b"owned")
            self.assertEqual(run(),["CallRate","ConditionalSOS","CallRate"])

    def test_restore_only_verified_empty_fields(self):
        line=b"SHELLDER,Water,,SLOWBRO,Land,,SLOWKING,Land,"
        flat=b"SHELLDER,Water,SLOWBRO,Land,SLOWKING,Land"
        original=b"[SLOWPOKE]\r\nConditionalSOS = "+line+b"\r\nName = Slowpoke\r\n"
        changed=original.replace(line,flat)
        self.assertEqual(validate_same_conditional_rewrite(original,changed,original),(original,1))
        for bad in (changed.replace(b"Slowpoke",b"Strange"),changed.replace(b"SLOWKING",b"EEVEE"),original):
            with self.assertRaises(ValueError):
                validate_same_conditional_rewrite(original,bad,original)
