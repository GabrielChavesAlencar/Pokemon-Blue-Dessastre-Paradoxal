"""Source-only copy/registration witness for the Windows portable Saffron recipe."""
import ast
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from scripts.battle_polish import install as presentation

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = "Plugins/ZZZZ Blue Story and Presentation"
NAME = "KantoSaffronGates.rb"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def checked_source(relative):
    return (ROOT / relative).read_text(encoding="utf-8-sig")


def extract(source, name):
    fn, = [stmt for stmt in ast.parse(source).body if isinstance(stmt,ast.FunctionDef) and stmt.name==name]
    return fn


def main():
    # Validate the launcher's real source chain. No downloader or compiler is invoked.
    source = checked_source("scripts/mapid_windows/acquire_inputs.py")
    require("install(ROOT,game,skip_kanto=True,install_windows_editor=False,isolated_region=\"kanto\")" in source,
            "official portable importer no longer prepares its base")
    source = checked_source("scripts/install_game.py")
    require("run([sys.executable,'scripts/launch_game.py','--game-dir',game,'--prepare-only'],project,env)" in source,
            "portable importer no longer uses the source installer")
    source = checked_source("scripts/launch_game.py")
    require("lab.install(project,game)" in source and "PluginManager.runPlugins" in source,
            "launcher no longer prepares plugins before the compiler")
    source = checked_source("scripts/battle_lab/launch.py")
    require("project/'scripts'/'battle_polish'/'install.py'" in source, "launcher no longer owns presentation")
    source = checked_source("scripts/mapid_windows/runtime_prepare.py")
    require(source.index('"PluginManager.runPlugins"') < source.index('"Compiler.main"') and
            '(data/"PluginScripts.rxdata").is_file()' in source,
            "portable build no longer checks plugin/compile order")
    source = checked_source("scripts/regions/pilot.py")
    require(r"Requires = Blue Battle Presentation and Story\nScripts = KantoPilot.rb\n" in source,
            "Kanto gameplay addon no longer depends on the presentation addon")
    script = extract(source, "copy_game")
    scope = {"shutil":shutil}
    exec(compile(ast.Module(body=[script],type_ignores=[]),"exact-pilot-copy_game","exec"),scope)
    original = (ROOT/"scripts/battle_polish"/NAME).read_bytes()
    with TemporaryDirectory(prefix="blue-saffron-source-chain-") as area:
        base, mounted = Path(area)/"base", Path(area)/"mounted"
        for directory in ("Audio","Data","Fonts","Graphics","PBS","Plugins"):
            (base/directory).mkdir(parents=True)
        mounted.mkdir()
        require(presentation.install(ROOT,base)>0,"actual presentation installer did not stage the addon")
        require((base/PLUGIN/NAME).read_bytes()==original,"incorrect copied Saffron source")
        require(presentation.install(ROOT,base)==0,"presentation source copy was not idempotent")
        scope["copy_game"](base,mounted)
        installed=mounted/PLUGIN/NAME
        require(installed.read_bytes()==original,"actual pilot copy dropped or rewrote Saffron")
        meta=(mounted/PLUGIN/"meta.txt").read_text(encoding="utf-8-sig")
        lines=[line.removeprefix("Scripts = ").split(",") for line in meta.splitlines()
               if line.startswith("Scripts = ")]
        require(len(lines)==1 and lines[0].count(NAME)==1 and
                lines[0].index("RegionStart.rb") < lines[0].index(NAME) < lines[0].index("Economy.rb"),
                "Saffron is not registered exactly once in the expected plugin slot")
        # Verify a real load of those installed bytes BEFORE the Kanto addon
        # exists; ordinary map calls are delegated without inspecting any saves.
        ruby = """
class Game_Map
  attr_reader :events
  def setup(id); @events = {}; :ordinary; end
end
class Game_Player; end
class Scene_Map; end
class PokemonMapFactory; end
load ARGV.fetch(0)
raise "addon order changed" if defined?(BlueKantoPilot)
raise "Saffron altered boot before Kanto addon" if BlueKantoSaffronGates.kanto?
map=Game_Map.new
raise "ordinary map setup changed" unless map.setup(366)==:ordinary && map.events.empty?
"""
        subprocess.run(["ruby","-e",ruby,str(installed)],cwd=mounted,check=True,timeout=30)
    print("MAPID_KANTO_SAFFRON_SOURCE_CHAIN_OK plugin_exact=1 registered=1 before_kanto_inert=1 native=0")


if __name__ == "__main__":
    main()
