import importlib.util,json,shutil,subprocess,sys,tempfile,unittest,zlib
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/official_rules'))
from prepare_restore import Marshal,RubyString,dump
def module(name,file):
    spec=importlib.util.spec_from_file_location(name,ROOT/file);obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj);return obj
setup=module('blue_setup','scripts/install_game.py');campaign=module('blue_launch','scripts/launch_game.py')
lab=module('blue_install_lab_files','scripts/battle_lab/launch.py')
class InstallationTests(unittest.TestCase):
    def fixture(self,root):
        source=root/'scripts/battle_lab';source.mkdir(parents=True)
        for name in ['launch.py',*lab.PLUGIN_FILES]:shutil.copy2(ROOT/'scripts/battle_lab'/name,source/name)
        game=root/'game';(game/'Data').mkdir(parents=True);(game/'PBS').mkdir()
        (game/'Game.exe').write_bytes(b'synthetic exe');(game/'PBS/pokemon.txt').write_text('[PIKACHU]')
        rows=[[1,RubyString(b'Other'),RubyString(zlib.compress(b'original script'))],[2,RubyString(b'Main'),RubyString(zlib.compress(b'    PluginManager.runPlugins\n    Compiler.main'))]]
        (game/'Data/Scripts.rxdata').write_bytes(b'\x04\x08'+dump(rows))
        return game
    def test_campaign_launch_from_zip_has_no_root_git_dependency_or_lab_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);game=self.fixture(root)
            (game/'Data/blue-battle-lab-request.txt').write_text('play')
            result=campaign.prepare(root,game)
            self.assertTrue(result['compileRequested']);self.assertFalse((game/'Data/blue-battle-lab-request.txt').exists())
            self.assertTrue((game/'Data/blue-compile-request.txt').is_file())
            first=(game/'Data/Scripts.rxdata').read_bytes();campaign.prepare(root,game)
            self.assertEqual(first,(game/'Data/Scripts.rxdata').read_bytes())
            rows=Marshal(first).read();self.assertEqual(zlib.decompress(rows[0][2]),b'original script')
            code=zlib.decompress(rows[1][2]).decode();self.assertEqual(code.count('# BLUE_CAMPAIGN_COMPILE_REQUEST'),1)
            self.assertIn("File.delete('Data/blue-compile-request.txt')",code)
            self.assertFalse((root/'.git').exists())
    @unittest.skipUnless(shutil.which("ruby"), "Ruby is required for the boot regression")
    def test_interrupted_native_compile_is_rearmed_until_it_finishes(self):
        ruby = """
module PluginManager
  def self.runPlugins
  end
end
module GameData
  def self.get_all_data_filenames
    [["species_metrics.dat", true]]
  end
end
module Compiler
  def self.main
    return unless $DEBUG
    abort "compile request missing" unless File.file?('Data/blue-compile-request.txt')
    File.binwrite("Data/species.dat", "partial data")
    exit 57 if ARGV.include?("interrupt")
    %w[species_metrics.dat map_connections.dat regional_dexes.dat trainer_lists.dat].each do |file|
      File.binwrite("Data/" + file, "compiled")
    end
  end
end
module BlueSinnohSharedEvents
  def self.preserve_authored_maps
    yield
  ensure
    abort "map protection lost its request" if $DEBUG && !File.file?('Data/blue-compile-request.txt')
  end
end
"""
        legacy_request = """    if File.file?('Data/blue-compile-request.txt') # BLUE_CAMPAIGN_COMPILE_REQUEST
      $DEBUG = true
      File.delete('Data/blue-compile-request.txt')
    end
    PluginManager.runPlugins
"""
        protected_compiler = """    blue_campaign_compile = proc do
    Compiler.main
    end
    if defined?(BlueSinnohSharedEvents)
      BlueSinnohSharedEvents.preserve_authored_maps(&blue_campaign_compile)
    else
      blue_campaign_compile.call
    end # BLUE_CAMPAIGN_PRESERVE_SINNOH_MAPS
"""
        for sinnoh, compiler in ((False, "    Compiler.main\n"), (True, protected_compiler)):
            with self.subTest(sinnoh=sinnoh), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                game = self.fixture(root)
                target = game / "Data/Scripts.rxdata"
                request = game / "Data/blue-compile-request.txt"
                if sinnoh:
                    (game / "Data/blue-sinnoh-shared-local.txt").write_bytes(b"local fixture")
                main = RubyString(zlib.compress((legacy_request + compiler).encode()))
                target.write_bytes(b"\x04\x08" + dump([[1, RubyString(b"Main"), main]]))
                campaign.prepare(root, game)
                first = target.read_bytes()
                self.assertTrue(campaign.prepare(root, game)["compileRequested"])
                self.assertEqual(target.read_bytes(), first)
                code = zlib.decompress(Marshal(first).read()[0][2]).decode()
                script = game / "compile_fixture.rb"
                script.write_text(ruby + code, encoding="utf-8")

                # An older interrupted boot left partial species data and had
                # already consumed its request. The new boot must recreate it.
                request.unlink()
                (game / "Data/species.dat").write_bytes(b"partial data")
                interrupted = subprocess.run(["ruby", str(script), "interrupt"], cwd=game, capture_output=True, timeout=20)
                self.assertEqual(interrupted.returncode, 57, interrupted.stderr.decode())
                self.assertTrue(request.is_file())
                self.assertFalse((game / "Data/species_metrics.dat").exists())
                completed = subprocess.run(["ruby", str(script)], cwd=game, capture_output=True, timeout=20)
                self.assertEqual(completed.returncode, 0, completed.stderr.decode())
                self.assertFalse(request.exists())
                self.assertEqual((game / "Data/species_metrics.dat").read_bytes(), b"compiled")
                reopened = subprocess.run(["ruby", str(script), "interrupt"], cwd=game, capture_output=True, timeout=20)
                self.assertEqual(reopened.returncode, 0, reopened.stderr.decode())
                self.assertFalse(request.exists())

    def test_resume_skips_completed_official_restore_and_refreshes_own_plugins(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);game=self.fixture(root)
            with patch.object(setup,'run') as run:
                setup.install(root,game,skip_kanto=True);self.assertEqual(run.call_count,4)
                self.assertIn('official_rules/restore.py',str(run.call_args_list[0]))
                run.reset_mock();setup.install(root,game,skip_kanto=True)
                self.assertEqual(run.call_count,3);self.assertNotIn('official_rules/restore.py',str(run.call_args_list))
    def test_unknown_partial_game_directory_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);game=root/'game';game.mkdir();save=game/'Game.rxdata';save.write_bytes(b'private save')
            with patch.object(setup.shutil,'which',return_value='git'),patch.object(setup,'run') as run:
                with self.assertRaisesRegex(RuntimeError,'parcial'):setup.ensure_base(root,game)
                run.assert_not_called();self.assertEqual(save.read_bytes(),b'private save')
    def test_base_fetch_uses_the_pinned_commit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);game=root/'game';calls=[]
            def simulate(command,*args):
                calls.append(list(map(str,command)))
                if 'checkout' in command:(game/'Game.exe').write_bytes(b'synthetic download')
            with patch.object(setup.shutil,'which',return_value='git'),patch.object(setup,'run',side_effect=simulate):setup.ensure_base(root,game)
            self.assertTrue(any('fetch' in c and setup.BASE_COMMIT in c for c in calls))
            self.assertTrue(any('checkout' in c and setup.BASE_COMMIT in c for c in calls))
if __name__=='__main__':unittest.main()
