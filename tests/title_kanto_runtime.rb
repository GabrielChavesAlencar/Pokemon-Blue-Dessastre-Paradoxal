# Pure Ruby regression for the original Essentials + Decades Auto Multi Save
# title menu. No graphics/ROM/saves/Windows process is required.
require "tmpdir"
require "fileutils"

def _INTL(text, *); text; end
$region_choices = []
$last_region_options = nil
def pbMessage(message, choices=nil, default=nil)
  $notices += 1
  $last_region_options = choices if choices
  choices ? $region_choices.shift : nil
end
def pbConfirmMessage(*); true; end
def require_check(condition, label)
  raise(label) unless condition
end

class PokemonLoad_Scene
  attr_accessor :queue
  attr_reader :displayed, :last_continue
  def pbStartScene(commands, has_continue, *args)
    @displayed = commands
    @with_save = has_continue
  end
  # Matches Decades' Auto Multi Save: TWO arguments and negative slot arrows.
  def pbChoose(commands, continue_idx)
    @last_continue = continue_idx
    @queue.shift
  end
end

$notices = 0
# Isolated UI fixture: no game saves are created by the title picker.
module BlueRegionStart
  class << self
    attr_accessor :integrated, :johto_integrated, :sinnoh_integrated, :galar_verified
    attr_reader :requests
    def request_initial(region)
      return false if region == "KANTO" && !integrated
      return false if region == "JOHTO" && !johto_integrated
      return false if region == "SINNOH" && !sinnoh_integrated
      return false if region == "GALAR" && !galar_verified
      (@requests ||= []) << region
      true
    end
    def kanto_integrated?; !!integrated; end
    def johto_spawn; johto_integrated ? [674,6,7] : nil; end
    def johto_install_proof; nil; end
    def sinnoh_spawn; sinnoh_integrated ? [452,9,8] : nil; end
    def galar_spawn; galar_verified ? [7021,7,7] : nil; end
  end
end
require File.expand_path(ARGV.fetch(0))
BlueKantoTitle.install

original = [" <- My Save -> ", "New Game", "Options", "Quit Game"]
scene = PokemonLoad_Scene.new
scene.queue = [1]
$region_choices = [0] # Novo Jogo -> Decades
scene.pbStartScene(original, true, nil, nil, 0)
require_check(scene.displayed == [" <- My Save -> ", "New Game", "Testar Kanto", "Testar Johto", "Testar Hoenn", "Options", "Quit Game"],
              "Kanto/Johto test options have wrong positions after Continue")
require_check(scene.pbChoose(original, 0) == 1, "New Game index changed")
require_check(scene.last_continue == 0, "Continue slot arrows were remapped")
require_check(original == [" <- My Save -> ", "New Game", "Options", "Quit Game"],
              "Original load command array was mutated")

scene.queue = [-3]
require_check(scene.pbChoose(original, 0) == -3, "Previous save-slot arrow changed")
scene.queue = [-2]
require_check(scene.pbChoose(original, 0) == -2, "Next save-slot arrow changed")

# Mystery Gift can appear before New Game in Decades' loader. Both the third
# slot and the ORIGINAL handler index must be preserved.
gift = [" <- Save 2 -> ", "Mystery Gift", "New Game", "Options", "Quit Game"]
scene2 = PokemonLoad_Scene.new
scene2.queue = [1, 5]
$region_choices = [0] # Preserve original New Game handler after Mystery Gift reordering
scene2.pbStartScene(gift, true, nil, nil, 0)
require_check(scene2.displayed == [" <- Save 2 -> ", "New Game", "Testar Kanto", "Testar Johto",
                                   "Testar Hoenn", "Mystery Gift", "Options", "Quit Game"],
              "Mystery Gift broke title menu order")
require_check(scene2.pbChoose(gift, 0) == 2, "New Game handler no longer maps to original")
require_check(scene2.pbChoose(gift, 0) == 1, "Mystery Gift handler no longer maps to original")

# In a first-time launch, without Continue, New Game must remain first.
fresh = ["New Game", "Options", "Quit Game"]
scene3 = PokemonLoad_Scene.new
scene3.queue = [0]
$region_choices = [0]
scene3.pbStartScene(fresh, false, nil, nil, 0)
require_check(scene3.displayed == ["New Game", "Testar Kanto", "Testar Johto", "Testar Hoenn", "Options", "Quit Game"],
              "No-save title order is invalid")
require_check(scene3.pbChoose(fresh, -1) == 0, "No-save New Game changed")

# Successful test choice dispatches to the original Quit command for native
# cleanup, rather than overwriting Decades' save profile or altering Game.start_new.
BlueKantoTitle.define_singleton_method(:launch) { true }
scene.queue = [2]
require_check(scene.pbChoose(original, 0) == 3, "Pilot success did not cleanly quit main game")
BlueKantoTitle.define_singleton_method(:launch) { false }
scene.queue = [2, 1]
$region_choices = [0] # Choose Decades after returning from unavailable pilot
require_check(scene.pbChoose(original, 0) == 1, "Pilot failure must return to normal title")

# Johto uses the fourth option and must never hijack Kanto or save-slot indexes.
BlueKantoTitle.define_singleton_method(:launch_johto) { true }
scene.queue = [3]
require_check(scene.pbChoose(original, 0) == 3, "Johto pilot success did not cleanly quit main game")
BlueKantoTitle.define_singleton_method(:launch_johto) { false }
scene.queue = [3, 1]
$region_choices = [0] # Choose Decades after returning from unavailable pilot
require_check(scene.pbChoose(original, 0) == 1, "Johto unavailable must return to normal title")

# Hoenn retains its explicit title shortcut.
BlueKantoTitle.define_singleton_method(:launch_hoenn) { true }
scene.queue = [4]
require_check(scene.pbChoose(original, 0) == 3, "Hoenn success did not cleanly quit main game")
BlueKantoTitle.define_singleton_method(:launch_hoenn) { false }
scene.queue = [4, 1]
$region_choices = [0] # Choose Decades after returning from unavailable pilot
require_check(scene.pbChoose(original, 0) == 1, "Unavailable Hoenn must return to title")

# New Game must choose a region BEFORE touching SaveData. The old shortcuts
# remain available and may not change Continue / Mystery Gift navigation.
require_check(BlueKantoTitle::START_REGIONS.map(&:first) == [
  "Decades", "Kanto", "Johto (piloto experimental)",
  "Hoenn (piloto experimental)", "Sinnoh (instalação necessária)",
  "Unova (indisponível)", "Kalos (indisponível)",
  "Alola (indisponível)", "Galar (indisponível)",
  "Paldea (indisponível)", "Hisui (indisponível)", "Voltar ao menu"
], "Region picker omitted an announced region")
# Kanto must start in the ORIGINAL Game.start_new branch, not spawn a new
# process or switch profiles as the old pilot-only selector did.
BlueRegionStart.integrated = true
$region_choices = [1]
scene.queue = [1]
require_check(scene.pbChoose(original, 0) == 1, "Integrated Kanto did not use native New Game")
require_check(BlueRegionStart.requests.last == "KANTO", "Kanto session choice not recorded")
require_check($last_region_options[1] == "Kanto", "Installed Kanto not shown as available")
BlueRegionStart.integrated = false
$region_choices = [1, 0]
scene.queue = [1]
require_check(scene.pbChoose(original, 0) == 1, "Missing Kanto silently opened its pilot")
require_check($last_region_options[1].include?("instalação necessária"),
              "Missing main Kanto install was advertised as ready")
require_check(BlueRegionStart.requests.last == "DECADES", "Decades fallback was not explicit")

# Private early-access Johto shares the original New Game branch.
BlueRegionStart.johto_integrated = true
$region_choices = [2]
scene.queue = [1]
require_check(scene.pbChoose(original, 0) == 1, "Integrated Johto must use native Game.exe")
require_check(BlueRegionStart.requests.last == "JOHTO", "Shared Johto session choice not recorded")
require_check($last_region_options[2] == "Johto", "Installed Johto label is incorrect")
BlueRegionStart.johto_integrated = false

# Main New Game may NEVER silently open a Johto pilot with a separate save.
# The explicit Testar Johto title command remains the isolated QA entry.
BlueKantoTitle.define_singleton_method(:launch_johto) { raise "Pilot must not be launched from New Game" }
$region_choices = [2, 0]
scene.queue = [1]
require_check(scene.pbChoose(original, 0) == 1, "Unavailable shared Johto did not ask again")
require_check($last_region_options[2].include?("instalação necessária"), "Uninstalled Johto claimed to be integrated")

# Hoenn retains its isolated fallback while the shared game is unavailable.
BlueKantoTitle.define_singleton_method(:launch_hoenn) { true }
$region_choices = [3]
scene.queue = [1]
require_check(scene.pbChoose(original, 0) == 3, "Hoenn fallback must start its isolated pilot")
require_check($last_region_options.length == 12, "Region list was not displayed")

isolated_sinnoh_launch = BlueKantoTitle.method(:launch_sinnoh)
BlueKantoTitle.define_singleton_method(:launch_sinnoh) { raise "Sinnoh pilot must not be launched from New Game" }
$region_choices = [4, 0]
scene.queue = [1]
require_check(scene.pbChoose(original, 0) == 1, "Unavailable Sinnoh did not ask again")
require_check($last_region_options[4] == "Sinnoh (instalação necessária)", "Uninstalled Sinnoh claimed to be integrated")

BlueRegionStart.sinnoh_integrated = true
$region_choices = [4]
scene.queue = [1]
require_check(scene.pbChoose(original, 0) == 1, "Integrated Sinnoh must use native Game.exe")
require_check(BlueRegionStart.requests.last == "SINNOH", "Shared Sinnoh session choice was not recorded")
require_check($last_region_options[4] == "Sinnoh", "Installed Sinnoh label is incorrect")
BlueRegionStart.sinnoh_integrated = false
BlueKantoTitle.define_singleton_method(:launch_sinnoh, isolated_sinnoh_launch)
BlueKantoTitle.define_singleton_method(:launch_johto) { false }
# Galar is an opt-in on the actual shared menu; no fallback when absent.
BlueRegionStart.galar_verified = false
before_galar = BlueRegionStart.requests.dup
$region_choices = [8,11]
require_check(BlueKantoTitle.choose_start_region == :cancel && BlueRegionStart.requests == before_galar,
              "Blocked Galar could initialize another region")
require_check(BlueKantoTitle.start_region_names[8] == "Galar (indisponível)", "Galar ready display leaked")
BlueRegionStart.galar_verified = true
require_check(BlueKantoTitle.start_region_names[8] == "Galar", "Verified Galar missing from title")
$region_choices = [8]
require_check(BlueKantoTitle.choose_start_region == :integrated && BlueRegionStart.requests.last == "GALAR",
              "Verified Galar not handed to original New Game")
BlueRegionStart.galar_verified = false

$region_choices = [5, 0]
scene.queue = [1]

require_check(scene.pbChoose(original, 0) == 1, "Future region silently started")
$region_choices = [11]
scene.queue = [1, 5]
require_check(scene.pbChoose(original, 0) == 2, "Cancel region choice did not return to title")
$region_choices = [-1]
scene.queue = [1, 6]
require_check(scene.pbChoose(original, 0) == 3, "Close region picker did not return to title")
# A pilot must still open its OWN New Game directly with no nested selector.

# Isolated pilot cannot spawn itself recursively from its own Game.exe.
Dir.mktmpdir("blue-title-") do |folder|
  Dir.chdir(folder) do
    File.write("Kanto pilot.json", "{}")
    isolated = PokemonLoad_Scene.new
    isolated.queue = [1]
    isolated.pbStartScene(original, true, nil, nil, 0)
    require_check(isolated.displayed == original, "Test option appeared inside the pilot")
    require_check(isolated.pbChoose(original, 0) == 1, "Pilot New Game no longer works")
    require_check(BlueKantoTitle.launcher.nil?, "Pilot may recursively launch another pilot")
    require_check(BlueKantoTitle.johto_launcher.nil?, "Kanto pilot may launch Johto recursively")
    require_check(!BlueKantoTitle.launch_sinnoh, "Kanto pilot may launch Sinnoh recursively")
  end
end

# The real launcher is resolved relative to game/Game.exe and must reference
# the project-owned BAT and Python pilot, never an arbitrary path.
Dir.mktmpdir("blue-title-root-") do |root|
  game = File.join(root, "game")
  FileUtils.mkdir_p(File.join(root, "scripts/regions"))
  FileUtils.mkdir_p(game)
  File.write(File.join(game, "Game.exe"), "native game")
  File.write(File.join(root, "KANTO_JOGAR_EXPERIMENTAL.bat"), "@echo off")
  File.write(File.join(root, "scripts/regions/pilot.py"), "# pilot")
  Dir.chdir(game) do
    previous_profile = ENV.delete("USERPROFILE")
    begin
      files = BlueKantoTitle.launcher
      require_check(files == [File.join(root, "KANTO_JOGAR_EXPERIMENTAL.bat"), root],
                    "Pilot launcher escaped the project root")
      require_check(BlueKantoTitle.johto_launcher.nil?, "Johto must not reuse Kanto launcher")
      require_check(!BlueKantoTitle.command_order(original, true).include?(:blue_test_sinnoh), "Main title offers a separate Sinnoh")
      File.write(File.join(root, "JOHTO_JOGAR_EXPERIMENTAL.bat"), "@echo off")
      File.write(File.join(root, "scripts/regions/pilot_johto.py"), "# isolated Johto pilot")
      require_check(BlueKantoTitle.johto_launcher == [File.join(root, "JOHTO_JOGAR_EXPERIMENTAL.bat"), root],
                    "Johto launcher must use only its own project-owned pilot")
      File.write(File.join(root, "SINNOH_JOGAR_EXPERIMENTAL.bat"), "@echo off")
      File.write(File.join(root, "scripts/regions/pilot_sinnoh.py"), "# isolated Sinnoh pilot")
      require_check(!BlueKantoTitle.launch_sinnoh, "Main title may launch a separate Sinnoh")
      hoenn = File.join(root, ".blue-work", "hoenn-pilot")
      FileUtils.mkdir_p(File.join(hoenn, "Data"))
      File.write(File.join(hoenn, "Game.exe"), "pilot")
      File.write(File.join(hoenn, "Hoenn pilot.json"), "{}")
      File.write(File.join(hoenn, "Data/blue-hoenn-pilot.txt"), "BLUE_HOENN_PILOT_V1")
      require_check(BlueKantoTitle.hoenn_launcher.nil?, "Hoenn needs compiled game data")
      File.write(File.join(hoenn, "Data/blue-hoenn-compiled.txt"), "compiled")
      require_check(BlueKantoTitle.hoenn_launcher == [File.join(hoenn, "Game.exe"), hoenn],
                    "Hoenn must use its own compiled pilot")
      full_hoenn = File.join(root, ".blue-work", "hoenn-imp-qa")
      FileUtils.mkdir_p(File.join(full_hoenn, "Data"))
      ["Game.exe", "Hoenn pilot.json", "Data/blue-hoenn-compiled.txt"].each do |name|
        FileUtils.cp(File.join(hoenn, name), File.join(full_hoenn, name))
      end
      require_check(BlueKantoTitle.hoenn_launcher == [File.join(full_hoenn, "Game.exe"), full_hoenn],
                    "Hoenn should prefer the current compiled pilot over the older copy")
      johto = File.join(root, ".blue-work", "johto-pilot")
      FileUtils.mkdir_p(File.join(johto, "Data"))
      File.write(File.join(johto, "Game.exe"), "pilot")
      File.write(File.join(johto, "Johto pilot.json"), "{}")
      File.write(File.join(johto, "Data", "blue-johto-qa-compiled.txt"), "compiled")
      require_check(BlueKantoTitle.johto_launcher == [File.join(johto, "Game.exe"), johto],
                    "Johto must open its compiled copy before looking for a BAT")
      Dir.chdir(hoenn) do
        require_check(BlueKantoTitle.hoenn_launcher.nil?, "Hoenn may launch itself recursively")
        require_check(BlueKantoTitle.command_order(original, true) == [0, 1, 2, 3],
                      "Regional options appeared inside Hoenn")
      end
    ensure
      ENV["USERPROFILE"] = previous_profile
    end
  end
end
puts "Third, fourth and fifth title options, save slots, Mystery Gift, pilot isolation and launcher paths OK"
