# Detached engine boundary fixture; no actual files or slots.
module BlueStory
  def self.choose_mode(mode); $PokemonGlobal.blue_story_mode = mode; end
  def self.story?; $PokemonGlobal.blue_story_mode == :story; end
end
module BlueCampaign
  def self.default_mechanics_for(r); {"test_region"=>r}; end
  def self.active?; BlueStory.story?; end
end
module BlueRegions
  def self.active?; BlueCampaign.active?; end
  def self.new_state(r); {"current"=>r, "initial"=>r, "leagues"=>[], "achievements"=>{}}; end
end
module BlueRegionStart
  def self.native_decades_start; $data_system.to_a + [2]; end
  def self.with_new_game
    s = $data_system.to_a
    yield
  ensure
    $data_system.start_map_id, $data_system.start_x, $data_system.start_y = s
  end
  def self.select_and_prepare
    $baseline_calls += 1
    true
  end
end
module BlueRegionTravel
  def self.installed?; $installed; end
  def self.lab_johto_points; $pairs["JOHTO"]; end
  def self.lab_hoenn_points; $pairs["HOENN"]; end
  def self.sinnoh_points; $pairs["SINNOH"]; end
end
module GameData
  module Species
    Spec = Struct.new(:id, :name)
    def self.try_get(mon); $missing == mon ? nil : Spec.new(mon, mon.to_s); end
  end
end
class Avatar
  attr_accessor :transparent, :refreshes
  def refresh_charset; @refreshes = (@refreshes || 0) + 1; end
end
class Pokemon
  attr_reader :species, :level, :owner
  def initialize(species, level, owner); @species, @level, @owner = species, level, owner; end
end
def _INTL(s,*a); s.sub("{1}",a[0].to_s); end
def pbMessage(*args)
  $labels = args[1]
  $menu_answer
end
def pbAddToPartySilent(mon)
  $player.party << mon
  $grant
end
def check(v, desc); raise desc unless v; end
def game
  $baseline_calls = 0
  $grant = $installed = true
  $missing = nil
  $menu_answer = 0
  $bag = {"POTION"=>1}.freeze
  $player = Struct.new(:party).new([])
  $game_player = Avatar.new
  $game_player.transparent = true
  $PokemonGlobal = Struct.new(:blue_regions,:blue_story_mode,:blue_campaign_started,:blue_campaign_mechanics,
                              :blue_campaign_departure,:blue_traditional_starters).new
  $data_system = Struct.new(:start_map_id,:start_x,:start_y).new(9001,9,7)
  $pairs = M::RUNTIME_POINTS.to_h { |r,p| [r, [p["arrival"],p["agent"]]] }
end

require ARGV[0]
M = BlueMapIDLabRegionalStart
game
check(!M.available?("JOHTO"), "enabled outside explicit staging")
travel_module = Object.send(:remove_const, :BlueRegionTravel)
check(M.enable! && M.enable!, "safe explicit install before later plugin source")
check(!M.available?("JOHTO") && !M.request_initial("JOHTO"), "unlock before Travel module")
Object.const_set(:BlueRegionTravel, travel_module)
check(M.available?("JOHTO"), "start failed to become eligible after Travel loaded")
check(BlueRegionStart.singleton_class.ancestors.count(M::FreshStart) == 1, "duplicate hook")
M::RUNTIME_POINTS.each do |r, pt|
  pt["starter_roster"].each_with_index do |species, i|
    game
    $menu_answer = i
    check(M.available?(r) && M.request_initial(r), "title request rejected")
    check($PokemonGlobal.blue_regions.nil? && $player.party.empty?, "title mutated state")
    # Direct SaveData-like invocation outside Game.start_new consumes nothing.
    BlueRegionStart.select_and_prepare
    check($baseline_calls == 1 && $player.party.empty?, "outside fresh scope altered")
    BlueRegionStart.with_new_game do
      BlueRegionStart.select_and_prepare
      check($data_system.to_a == pt["arrival"][0,3], "wrong native start")
      check($player.party.map { |mon| [mon.species,mon.level,mon.owner] } == [[species.to_sym,5,$player]], "starter differs")
      check($PokemonGlobal.blue_regions == BlueRegions.new_state(r).merge("decades_first_arrival"=>[9001,9,7,2]), "fresh flags differ")
      check(BlueStory.story? && BlueRegions.active? && $PokemonGlobal.blue_campaign_started &&
            !$PokemonGlobal.blue_campaign_departure && $PokemonGlobal.blue_traditional_starters &&
            $PokemonGlobal.blue_campaign_mechanics == {"test_region"=>r}, "normal travel/campaign scope inactive")
      check($labels == pt["starter_roster"]+["Voltar"] && !$game_player.transparent && $game_player.refreshes == 1, "avatar/menu")
      check($bag == {"POTION"=>1}, "normal bag changed")
      BlueRegionStart.select_and_prepare
      check($player.party.length == 1 && $baseline_calls == 2, "request not one-shot")
    end
    check($data_system.to_a == [9001,9,7], "stock system coords changed")
  end
end
game
$menu_answer = 3
check(!M.request_initial("JOHTO") && $player.party.empty? && $PokemonGlobal.blue_regions.nil?, "cancel mutated state")
$installed = false
check(!M.available?("HOENN") && !M.request_initial("HOENN"), "unstaged build accepted")
game
$missing = :TURTWIG
check(!M.available?("SINNOH"), "missing compiled species")
game
$pairs["SINNOH"] = [[3002,18,18,2],[3002,18,18,8]]
check(!M.available?("SINNOH"), "agent collision")
game
check(M.request_initial("HOENN"), "pending guard")
$grant = false
begin
  BlueRegionStart.with_new_game { BlueRegionStart.select_and_prepare }
  raise "failed grant passed"
rescue RuntimeError => e
  raise unless e.message.include?("Pokémon inicial")
end
check($player.party.empty? && $PokemonGlobal.blue_regions.nil? && $data_system.to_a == [9001,9,7], "failed grant partial")
puts "MAPID_LAB_ADAPTED_START_RUNTIME_FIXTURE_OK choices=9 native=0 real_saves=0"
