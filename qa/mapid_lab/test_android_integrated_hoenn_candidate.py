from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import zlib

from qa.mapid_lab.android_integrated_hoenn_candidate import FIXED, PREFIX, render_manual_candidate, trusted_stamp, with_manual_boot
from qa.mapid_lab.android_integrated_script_bridge import entries
from scripts.official_rules.prepare_restore import RubyString,dump


class CandidateProvider(unittest.TestCase):
    def test_syntax_and_platform_boundary(self):
        stamp=trusted_stamp("a"*32,"b"*64,"c"*64,{f:"d"*64 for f in FIXED})
        ruby=render_manual_candidate(Path.cwd(),stamp,sha256(stamp).hexdigest())
        self.assertNotIn(b"MAPID_HOENN_PHYSICAL_WINDOWS_RELEASE_V1",ruby)
        self.assertIn((PREFIX+"a"*32).encode(),ruby)
        self.assertIn(b"ANDROID_CANDIDATE_ONLY",ruby)
        p=subprocess.run(["ruby","-c"],input=ruby,capture_output=True,timeout=20)
        self.assertEqual(p.returncode,0,p.stderr)
        p=subprocess.run(["ruby","-"],input=ruby+b"\nabort 'unexpected binding' if BlueMapIDHoennPhysicalRelease.bind_android_candidate!\n",capture_output=True,timeout=20)
        self.assertEqual(p.returncode,0,p.stderr)

    def test_altered_binding_refused(self):
        stamp=trusted_stamp("a"*32,"b"*64,"c"*64,{f:"d"*64 for f in FIXED})
        changed=json.loads(stamp)
        changed["manual_play_verified"]=True
        raw=json.dumps(changed).encode()
        with self.assertRaises(ValueError):
            render_manual_candidate(Path.cwd(),raw,sha256(raw).hexdigest())
        with self.assertRaises(ValueError):
            render_manual_candidate(Path.cwd(),stamp,"f"*64)

    def test_normal_boot_injected_once(self):
        original=b"\x04\x08"+dump([[1,RubyString(b"Input"),RubyString(zlib.compress(b"x=1"))],
                        [2,RubyString(b"Main"),RubyString(zlib.compress(b"    Game.set_up_system"))]])
        result=with_manual_boot(original)
        old,new=entries(original),entries(result)
        self.assertEqual(old[0],new[0]);self.assertIn(b"bind_android_candidate!",new[1][2])
        with self.assertRaises(ValueError):
            with_manual_boot(result)

    def test_real_directory_identity_with_aliased_reported_cwd(self):
        stamp=trusted_stamp("a"*32,"b"*64,"c"*64,{f:"d"*64 for f in FIXED})
        ruby=render_manual_candidate(Path.cwd(),stamp,sha256(stamp).hexdigest())
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            actual=root/(PREFIX+"a"*32)
            shadow=root/"other"/(PREFIX+"a"*32)
            ready="Data/blue-mapid-android-manual-candidate-ready.json"
            lease="Data/blue-mapid-hoenn-android-candidate.json"
            for scope in (actual,shadow):
                (scope/"Data").mkdir(parents=True)
                (scope/ready).write_bytes(b"same")
                (scope/lease).write_bytes(b"same")
            script=ruby.replace(b'"/storage/emulated/0/Download"',json.dumps(str(root)).encode())
            script+=b"""
def Dir.pwd
  "/different/runtime/reported/working-directory"
end
abort 'wrong real identity state' unless BlueMapIDHoennPhysicalRelease.owned_directory? == (ENV["EXPECTED"]=="1")
"""
            import os
            for scope,expected in ((actual,"1"),(shadow,"0")):
                reply=subprocess.run(["ruby","-"],input=script,cwd=scope,capture_output=True,
                                     env=dict(os.environ,EXPECTED=expected),timeout=20)
                self.assertEqual(reply.returncode,0,reply.stderr)
            (actual/ready).unlink()
            (actual/ready).symlink_to(shadow/ready)
            reply=subprocess.run(["ruby","-"],input=script,cwd=actual,capture_output=True,
                                 env=dict(os.environ,EXPECTED="0"),timeout=20)
            self.assertEqual(reply.returncode,0,reply.stderr)
