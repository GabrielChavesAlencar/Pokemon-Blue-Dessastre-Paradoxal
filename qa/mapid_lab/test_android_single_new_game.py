"""Exercise Android title dispatch using the actual rendered Ruby scene."""
from pathlib import Path
import shutil
import subprocess
import unittest

from scripts.mapid_windows.regional_title_adapter import render


ROOT = Path(__file__).resolve().parents[2]
STOCK = ROOT / "scripts/battle_polish/TitleKanto.rb"
RUBY = shutil.which("ruby")


HARNESS = r'''
def _INTL(text, *_args)
  text
end

def check(value, label)
  raise "Android title regression: #{label}" unless value
end

class PokemonLoad_Scene
  attr_reader :native_labels, :native_choices

  def initialize(choices)
    @queued = choices.dup
    @native_choices = []
  end

  def pbStartScene(commands, *_args)
    @native_labels = commands
  end

  def pbChoose(*args)
    @native_choices << args
    raise "unexpected native choice" if @queued.empty?
    @queued.shift
  end
end

def pbMessage(text, labels = nil, _default = nil)
  if labels
    check(text == "Em qual região deseja começar um novo jogo?", "picker prompt")
    $picker_labels << labels
    check(!$picker_choices.empty?, "unexpected region picker")
    desired = $picker_choices.shift
    labels.index { |entry| entry == desired } || raise("missing choice: #{desired}")
  else
    $notices << text
  end
end

module BlueRegionTravel
  def self.installed?
    $mapid_ready
  end

  def self.lab_johto_points
  end

  def self.lab_hoenn_points
  end

  def self.sinnoh_points
  end
end

module BlueRegionStart
  def self.request_initial(region)
    $requested << region
    true
  end

  def self.kanto_integrated?
    true
  end
end

module BlueMapIDLabRegionalStart
  def self.available?(region)
    $available.include?(region)
  end

  def self.request_initial(region)
    $requested << region
    available?(region)
  end
end

def run_scene(commands, choices, regions, continue_idx: nil, mapid_ready: true, available: %w[JOHTO HOENN SINNOH])
  $mapid_ready = mapid_ready
  $available = available
  $picker_choices = regions
  $picker_labels = []
  $requested = []
  $notices = []
  scene = PokemonLoad_Scene.new(choices)
  scene.pbStartScene(commands, !continue_idx.nil?, nil, nil, 0)
  check(scene.native_labels == commands, "native labels changed or Testar appeared")
  check($requested.empty?, "requested a region while rendering the menu")
  result = continue_idx.nil? ? scene.pbChoose(commands) : scene.pbChoose(commands, continue_idx)
  check($picker_choices.empty?, "expected picker never ran")
  expected_native_args = continue_idx.nil? ? [commands] : [commands, continue_idx]
  check(scene.native_choices.all? { |args| args == expected_native_args }, "native loader arity/index changed")
  result
end

# The entire actual rendered title source is appended here, not a copied menu.
'''
EXPECTATIONS = r'''
module BlueKantoTitle
  def self.launch_hoenn
    raise "Android picker must not try to launch a separate executable"
  end
end

buttons = ["Continue", "New Game", "Options", "Quit Game"]
check(run_scene(buttons, [0], [], continue_idx: 0) == 0, "Continue dispatch")
check($requested.empty? && $picker_labels.empty?, "Continue touched the new-game path")
check(run_scene(buttons, [1, 2], ["Voltar ao menu"], continue_idx: 0) == 2, "return from picker")
check($requested.empty?, "cancel mutated region selection")
%w[Decades Kanto Johto Hoenn Sinnoh].each do |name|
  check(run_scene(buttons, [1], [name], continue_idx: 0) == 1, "#{name} new game dispatch")
  check($requested == [name.upcase], "#{name} was not handed off once to its native start")
end
check(run_scene(buttons, [1, 3], ["Hoenn (início direto em preparação)", "Voltar ao menu"],
                continue_idx: 0, mapid_ready: false) == 3, "missing readiness should refuse start")
check($requested.empty? && $notices.length == 1, "missing proof attempted a regional request")
check(run_scene(buttons, [1, 3], ["Hoenn (início direto em preparação)", "Voltar ao menu"],
                continue_idx: 0, available: %w[JOHTO SINNOH]) == 3, "false provider should refuse start")
check($requested.empty? && $notices.length == 1, "false provider attempted a regional request")
check(run_scene(buttons, [1, 3], ["Unova (indisponível)", "Voltar ao menu"], continue_idx: 0) == 3,
      "unverified region should never start Decades instead")
check($requested.empty?, "unverified region touched a start")
check(run_scene(["New Game", "Options"], [0], ["Johto"]) == 0, "picker must work without Quit Game")
check($requested == ["JOHTO"], "single-argument loader lost selection")
puts "MAPID_ANDROID_ONE_NEW_GAME_SCENE_OK"
'''


class AndroidSingleNewGame(unittest.TestCase):
    def test_android_opt_in_and_legacy(self):
        source = STOCK.read_text(encoding="utf-8-sig")
        legacy, mobile = render(source), render(source, android_single_new_game=True)
        self.assertEqual(legacy, render(source, android_single_new_game=False))
        self.assertNotIn("MAPID_ANDROID_SINGLE_NEW_GAME", legacy)
        self.assertIn("ordered << :blue_test_kanto", legacy)
        self.assertEqual(mobile.count("MAPID_ANDROID_SINGLE_NEW_GAME = true"), 1)
        self.assertLess(mobile.index("return indices if MAPID_ANDROID_SINGLE_NEW_GAME"),
                        mobile.index("ordered << :blue_test_kanto"))
        with self.assertRaisesRegex(ValueError, "already staged"):
            render(mobile, android_single_new_game=True)

    @unittest.skipUnless(RUBY, "Ruby executable is required for the native title Scene test")
    def test_rendered_mobile_scene(self):
        source = STOCK.read_text(encoding="utf-8-sig")
        title = render(source, android_single_new_game=True)
        result = subprocess.run([RUBY, "-"], input=HARNESS + "\n" + title + "\n" + EXPECTATIONS,
                                text=True, encoding="utf-8", capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "MAPID_ANDROID_ONE_NEW_GAME_SCENE_OK")


if __name__ == "__main__":
    unittest.main()
