# frozen_string_literal: true
# ADR: do not render donor art or infer map geometry from this proof.
require_relative "alola_starter_native"

module AlolaHomeNative
  remove_const(:SPRITE)
  SPRITE="AlolaNeutralQASprite"

  def self.stock_map
    Integer(ENV.fetch("BLUE_ALOLA_STOCK_MAP"),10)
  end

  def self.set_fixture_home_after_native_values
    return unless @spawn_fixture
    need($data_system.start_map_id==stock_map && $PokemonGlobal && $player.party.empty?,
         "unexpected Decades selection or populated player")
    $data_system.start_map_id=6027
    $data_system.start_x=4
    $data_system.start_y=3
    @spawn_fixture=false
    @spawn_calls+=1
  end

  def self.start_isolated_home
    need(defined?(BlueRegionStart::SaveValues) &&
      SaveData.singleton_class.ancestors.include?(BlueRegionStart::SaveValues),
      "expected compiled regional start hook")
    SaveData.singleton_class.prepend(IsolatedHomeSpawn)
    @spawn_fixture=true
    @spawn_calls=0
    Game.start_new
    need(@spawn_calls==1 && $data_system.start_map_id==stock_map,
         "home fixture modified the native start")
  ensure
    @spawn_fixture=false
  end

  def self.visitor_case(saves,nonce,species)
    Game.start_new
    need($game_map.map_id==stock_map,"visitor did not start in Decades")
    before=Pokemon.new(:BULBASAUR,8)
    $player.party.replace([before])
    visit_route
    script_choices([])
    with_action(saves) { |ev| action(ev,:visitor) }
    need($player.party==[before] && EVENT.receipt.nil? && @prompts==0 &&
      Dir.empty?(saves),"visitor party or campaign was modified")
    File.binwrite("Data/alola-home6027-visitor_#{species.downcase}.txt",[nonce,VISITOR,species].join(","))
  end

  # mkxp-z ships the Digest facade but not a loadable SHA-256 implementation
  # on this boot path. Compare bytes inside the engine and keep the independent
  # SHA-256 comparison in the hosted runner, before and after the cold process.
  def self.cold_case(saves,nonce,species,slot)
    need(File.file?(slot),"cold process missing scratch File A")
    original=File.binread(slot)
    data=SaveData.read_from_file(slot)
    need(SaveData.valid?(data),"scratch slot invalid before cold load")
    SaveData.mark_values_as_unloaded
    previous=$player
    Game.load(data)
    need($scene.is_a?(Scene_Map) && !$player.equal?(previous) && position==EVENT::SITE &&
      $player.party.length==1 && $player.party[0].species==species.to_sym &&
      EVENT.receipt.is_a?(Hash) && EVENT.receipt["species"]==species,
      "native cold load lost starter, position or receipt")
    script_choices([])
    with_action_after_save(saves) { |ev| action(ev,:already_granted) }
    need(@prompts==0 && $player.party.length==1 && original==File.binread(slot),
      "reopening duplicated a starter or rewrote the slot")
    File.binwrite("Data/alola-home6027-reopen_#{species.downcase}.txt",[nonce,COLD,species].join(","))
  end

  def self.run
    nonce=ENV.fetch("BLUE_ALOLA_HOME6027_NONCE")
    profile=File.realpath(ENV.fetch("BLUE_ALOLA_HOME6027_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase==profile.downcase,
      "not a disposable profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    phase=ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    if phase=="baseline"
      Game.start_new
      need($game_map.map_id==stock_map && Dir.empty?(saves) &&
           [6027,6010].none? { |id| File.exist?("Data/Map#{id}.rxdata") },"baseline changed")
      File.binwrite("Data/alola-home6027-baseline.txt",[nonce,BASE,stock_map].join(","))
      return
    end
    AlolaIkiSeamSaveBoundary.install!
    species=ENV.fetch("BLUE_ALOLA_STARTER")
    need(AlolaStarterTransaction::STARTERS.include?(species) && GameData::Species.try_get(species.to_sym),
      "starter species unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    need(File.dirname(slot).downcase==saves.downcase,"File A outside runner profile")
    if phase=="visitor_#{species.downcase}" && Dir.empty?(saves)
      visitor_case(saves,nonce,species)
    elsif phase=="grant_#{species.downcase}" && Dir.empty?(saves)
      grant_case(saves,nonce,species,slot)
    elsif phase=="reopen_#{species.downcase}" && Dir.children(saves)==[File.basename(slot)]
      cold_case(saves,nonce,species,slot)
    else
      raise "unexpected phase or save files"
    end
  end
end
