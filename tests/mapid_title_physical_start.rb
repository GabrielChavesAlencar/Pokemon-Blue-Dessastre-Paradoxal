# Detached source contract; no game assets, engine, slots or real saves.
require "tmpdir"
require "fileutils"

module BlueRegionStart
  def self.select_and_prepare; :legacy; end
  def self.with_new_game; yield; end
  def self.native_decades_start; [9001,9,7,2]; end
end
module BlueRegionTravel
  def self.installed?; true; end
end
module BlueRegions
  def self.new_state(r)
    {"version"=>1, "initial"=>r, "current"=>r, "leagues"=>[], "achievements"=>{}}
  end
  def self.active?
    $PokemonGlobal.blue_story_mode == :story
  end
end
module BlueCampaign
  def self.default_mechanics_for(r); {"region"=>r}; end
end
module BlueStory
  def self.choose_mode(m); $PokemonGlobal.blue_story_mode = m; end
end

def pbMessage(*args); raise "regional title must not offer a starter"; end
def pbAddToPartySilent(*args); raise "regional title must not award a starter"; end
def pbRgssExists?(path); File.file?(path); end
def load_data(path); Struct.new(:width,:height,:events).new(64,64,{}); end
def assert(ok,what); raise what unless ok; end

require_relative "../scripts/mapid_windows/RegionalStartRuntime"
S = BlueMapIDLabRegionalStart
assert(S.enable!, "Lab opt-in not installed")
assert(!S.available?("JOHTO") && !S.request_initial("HOENN"), "travel alone offered a fresh prologue")
assert(BlueRegionStart.select_and_prepare == :legacy, "legacy Kanto/Decades route touched")

module BlueMapIDRegionalPrologue
  class << self
    attr_accessor :spawn
    def verified_spawn(region); spawn; end
  end
end
Proto = BlueMapIDRegionalPrologue
Metadata = Struct.new(:blue_regions, :blue_story_mode, :blue_campaign_started, :blue_campaign_mechanics,
                      :blue_campaign_departure, :blue_traditional_starters)
SystemFixture = Struct.new(:start_map_id,:start_x,:start_y)
Avatar = Struct.new(:transparent) do
  def refresh_charset; self; end
end

Dir.mktmpdir do |tmp|
  Dir.chdir(tmp) do
    FileUtils.mkdir_p("Data")
    File.write("Data/Map1002.rxdata","fixture")
    File.write("Data/Map2004.rxdata","fixture")
    File.write("Data/Map3002.rxdata","fixture")
    [["JOHTO",1002], ["HOENN",2004], ["SINNOH",3002]].each do |region,id|
      Proto.spawn = [id,5,7,2]
      assert(S.available?(region) && S.request_initial(region), "verified region did not select")
      assert(S.consume_initial.nil?, "Continue received a pending new-game request")
      $PokemonGlobal = Metadata.new
      $player = Struct.new(:party).new([])
      $game_player = Avatar.new(true)
      $data_system = SystemFixture.new(9001,9,7)
      BlueRegionStart.with_new_game do
        assert(BlueRegionStart.select_and_prepare == true,"native fresh route refused")
        assert($data_system.to_a == [id,5,7] && $player.party.empty?, "not a fresh empty-party start")
        assert($PokemonGlobal.blue_regions["initial"] == region,"wrong region")
        assert(BlueRegionStart.select_and_prepare == :legacy,"fresh selection ran twice")
        state = $PokemonGlobal.blue_regions
        assert(S.prologue_pending?(region) && S.prologue_in_progress?(region),"fresh prologue flag absent")
        $PokemonGlobal.blue_regions = Marshal.load(Marshal.dump(state))
        assert(S.prologue_pending?(region),"serialized pending start was lost")
        mon = Struct.new(:species,:level).new(S::PARTNERS.fetch(region).first,5)
        legacy = BlueRegions.new_state(region)
        $PokemonGlobal.blue_regions = legacy
        $player.party << mon
        assert(!S.prologue_in_progress?(region) && !S.record_prologue_starter!(region,mon),
               "older title-granted save was marked pending")
        $player.party.clear
        $PokemonGlobal.blue_regions = state
        other = ["JOHTO","HOENN","SINNOH"].find { |r| r != region }
        state["current"] = other
        assert(!S.prologue_in_progress?(region) && !S.prologue_in_progress?(other),
               "visitor received a local or foreign prologue")
        state["current"] = region
        assert(!S.record_prologue_starter!(region,mon) && !S.finish_prologue!(region),
               "unfinished physical grant was recorded")
        $player.party << mon
        wrong = Struct.new(:species,:level).new(:PIKACHU,5)
        assert(!S.record_prologue_starter!(region,wrong),"unowned Pokémon was recorded")
        assert(S.record_prologue_starter!(region,mon) && !S.prologue_pending?(region) &&
               S.prologue_in_progress?(region),"physical grant finished or remained pending too soon")
        assert(!S.record_prologue_starter!(region,mon),"physical grant was accepted twice")
        assert(S.finish_prologue!(region) && !S.prologue_in_progress?(region) &&
               !S.finish_prologue!(region),"duplicate or incomplete prologue ending")
      end
    end
    Proto.spawn = [1002,5,7,2]
    assert(!S.available?("SINNOH"), "wrong-region map accepted")
    assert(S.request_initial("JOHTO"), "expected valid fixture")
    Proto.spawn = [1002,7,5,2]
    begin
      BlueRegionStart.with_new_game { BlueRegionStart.select_and_prepare }
      raise "changed scene accepted"
    rescue RuntimeError => e
      assert(e.message.include?("início não validado"), e.message)
    end
    File.write("Data/blue-compile-request.txt","compile")
    assert(!S.request_initial("JOHTO"), "pending compiler did not gate title")
  end
end
puts "MAPID_TITLE_REGION_ONLY_FIXTURE_OK regions=3 party_empty=3 starter_menu=0 starter_awards=0 old_or_visit_pending=0 persisted_prologues=3 runtime_end_to_end=0"
