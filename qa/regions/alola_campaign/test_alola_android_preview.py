"""Exercise storage and packaging boundaries without the phone or a saved game."""
from pathlib import Path
import tempfile
import unittest
import zlib
import alola_android_preview as v
from scripts.official_rules.prepare_restore import Marshal,RubyString,dump

class TestAlolaAndroidPreview(unittest.TestCase):
    def test_checked_boot_keeps_native_entry_and_scopes_plugin_reload(self):
        original=b"    PluginManager.runPlugins\n    Compiler.main\n    Game.initialize\n    Game.set_up_system\n"
        full=b"\x04\x08"+dump([[0,RubyString(b"Main"),RubyString(zlib.compress(original))]])
        result=Marshal(v.startup(full)).read()
        code=zlib.decompress(result[0][2])
        self.assertLess(code.index(b"seal_storage!"),code.index(b"PluginManager.runPlugins"))
        self.assertLess(code.index(b"PluginManager.runPlugins"),code.index(b"install!"))
        self.assertLess(code.index(b"install!"),code.index(b"Game.initialize"))
        self.assertLess(code.index(b"Game.initialize"),code.index(b"install_encounters!"))
        self.assertIn(b"    BlueAlolaAndroidPreview.install_encounters!\n    Game.set_up_system",code)
        broken=b"\x04\x08"+dump([[0,RubyString(b"Main"),RubyString(zlib.compress(b""))]])
        with self.assertRaises(ValueError): v.startup(broken)

    def test_copy_allowlist_and_shield(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent=Path(tmp)
            src=parent/"actual"; target=parent/"preview"
            for p in [src/"Data",src/"Saves",src/"Graphics",src/"Plugins"/"SaveBackups",target]:
                p.mkdir(parents=True,exist_ok=True)
            (src/"Game.ini").write_text("[Game]\nTitle=Original\n")
            (src/"Game.exe").write_bytes(b"pick in JoiPlay")
            (src/"Data"/"Map007.rxdata").write_bytes(b"shared data")
            (src/"Data"/"File A.rxdata").write_bytes(b"old save")
            (src/"Data"/"Game.rxdata").write_bytes(b"old save")
            (src/"Saves"/"File B.rxdata").write_bytes(b"private")
            (src/"Plugins"/"SaveBackups"/"File C.rxdata").write_bytes(b"private")
            (src/"ATUALIZAR-ANDROID.py").write_bytes(b"not a preview updater")
            (src/"Data"/"Link.rxdata").symlink_to(src/"Saves"/"File B.rxdata")
            with self.assertRaises(ValueError): v.verify_shield(src,src/"preview")
            with self.assertRaises(ValueError): v.verify_shield(src,target)
            v.verify_shield(src,parent/"new")
            v.copy_game(src,target,{"Game.ini"})
            self.assertEqual((target/"Data"/"Map007.rxdata").read_bytes(),b"shared data")
            self.assertTrue((target/"Game.exe").is_file())
            for bad in ["Game.ini","Data/File A.rxdata","Data/Game.rxdata","Saves","Plugins/SaveBackups",
                        "Data/Link.rxdata","ATUALIZAR-ANDROID.py"]:
                self.assertFalse((target/bad).exists(),bad)
            self.assertEqual((src/"Data"/"File A.rxdata").read_bytes(),b"old save")

if __name__=="__main__":
    unittest.main()
