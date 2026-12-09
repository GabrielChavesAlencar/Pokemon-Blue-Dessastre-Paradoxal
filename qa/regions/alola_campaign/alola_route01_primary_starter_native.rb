# frozen_string_literal: true
require_relative "alola_seam_iki_diagnose"
require_relative "alola_starter_event"

module AlolaHomeNative
  BASE="ALOLA_PRIMARY_STARTER_STOCK_OK"
  GRANT="ALOLA_PRIMARY_STARTER_NATIVE_GRANT_OK"
  COLD="ALOLA_PRIMARY_STARTER_NATIVE_COLD_OK"
  VISITOR="ALOLA_PRIMARY_STARTER_NATIVE_VISITOR_NO_GRANT_OK"
  EVENT=AlolaStarterEvent
  PRIMARY_SITE = EVENT::PRIMARY_SITE

  # The authenticated Kanto fixture deliberately selects Kanto in its own
  # SaveData hook. Compose a one-shot QA spawn *after* that hook and *before*
  # the map factory, rather than changing any installed region policy or faking
  # new game with setup/moveto. Visitor and cold-load processes never enable it.
  module IsolatedHomeSpawn
    def load_new_game_values(*args,**opts,&block)
      result=super
      AlolaHomeNative.set_fixture_home_after_native_values
      result
    end
  end

  def self.set_fixture_home_after_native_values
    return unless @spawn_fixture
    need($data_system.start_map_id==278 && $PokemonGlobal && $player.party.empty?,
         "unexpected stock regional selection or initialized player")
    $data_system.start_map_id=6027
    $data_system.start_x=4
    $data_system.start_y=3
    @spawn_fixture=false
    @spawn_calls+=1
  end

  def self.start_isolated_home
    need(defined?(BlueRegionStart::SaveValues) &&
      SaveData.singleton_class.ancestors.include?(BlueRegionStart::SaveValues),
      "expected the pinned regional new-game hook")
    SaveData.singleton_class.prepend(IsolatedHomeSpawn)
    @spawn_fixture=true
    @spawn_calls=0
    Game.start_new
    need(@spawn_calls==1 && $data_system.start_map_id==278,
         "home spawn was not one-shot or changed the stock map configuration")
  ensure
    @spawn_fixture=false
  end

  def self.need(ok,line)
    raise line unless ok
  end

  def self.position
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.mount
    actor = $game_map.events[3]
    need(position==PRIMARY_SITE && $game_map.events.keys.sort==[1,3] &&
         actor && actor.name==EVENT::ACTOR && [actor.x,actor.y]==EVENT::PRIMARY_OFFER &&
         actor.trigger==0,"persisted starter event missing")
    actor
  end

  def self.action(ev, expected)
    need(position==PRIMARY_SITE && $game_map.events[3].equal?(ev),"event moved before action")
    EVENT.clear_primary_result
    $game_player.turn_up
    need($game_player.check_event_trigger_there([0]),"Action did not trigger the physical event")
    t=System.uptime+10
    loop do
      Graphics.update
      Input.update
      $scene.update
      need(System.uptime<t,"starter interpreter failed to settle")
      break if EVENT.last_primary_result && !pbMapInterpreter.running? && !$game_map.events.values.any?(&:starting)
    end
    need(EVENT.last_primary_result==expected && position==PRIMARY_SITE && !$game_temp.player_transferring,
      "wrong native starter result: #{EVENT.last_primary_result.inspect}, expected #{expected}")
  end

  def self.with_action(saves)
    old=$scene
    $scene=Scene_Map.new
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    $game_system.encounter_disabled=true
    AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
      ev=mount
      begin
        yield ev
      ensure
        need($game_map.events[3].equal?(ev),"starter actor ownership drift")
      end
    end
  ensure
    $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
    $scene=old
  end

  def self.visit_route
    $map_factory.setup(6010)
    $game_player.moveto(*PRIMARY_SITE[1..])
    need(position==PRIMARY_SITE,"scratch starting tile outside the event")
  end

  def self.physical_leg(file,saves)
    old=$scene
    $scene=Scene_Map.new
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    $game_system.encounter_disabled=true
    AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
      File.readlines("Data/#{file}",chomp:true).each do |line|
        dir,mid,x,y=line.split(",").map { |n| Integer(n,10) }
        expected=[mid,x,y]
        need($game_player.passable?($game_player.x,$game_player.y,dir),"blocked before #{expected.inspect}")
        $game_player.move_generic(dir,true)
        deadline=System.uptime+12
        quiet=0
        loop do
          Graphics.update
          Input.update
          $scene.update
          need(System.uptime<deadline,"physical itinerary expected #{expected.inspect}, got #{position.inspect}")
          settled=!$game_player.moving? && !$game_temp.player_transferring &&
                  !pbMapInterpreter.running?
          quiet=position==expected && settled ? quiet+1 : 0
          break if quiet>=3
        end
      end
    end
  ensure
    $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
    $scene=old
  end

  # Actual input is dispatched by the engine. Only the dialogue choice is
  # supplied by the probe (no GUI focus or keyboard dependence on Windows).
  def self.script_choices(list)
    @script=list.dup
    @prompts=0
    EVENT.define_singleton_method(:ask) do |names|
      AlolaHomeNative.scripted_choice(names)
    end
  end

  def self.scripted_choice(names)
    expected=AlolaStarterTransaction::STARTERS.map { |s| GameData::Species.get(s.to_sym).name }
    need(names==expected+[EVENT::CANCEL] && !@script.empty?,"wrong menu or unexpected duplicate offer")
    @prompts+=1
    @script.shift
  end


  def self.visitor_case(saves,nonce,species)
    Game.start_new
    need($game_map.map_id==278,"visitor did not start in Kanto")
    before=Pokemon.new(:BULBASAUR,8)
    $player.party.replace([before])
    visit_route
    script_choices([])
    with_action(saves) { |ev| action(ev,:visitor) }
    need($player.party==[before] && EVENT.receipt.nil? && @prompts==0 &&
         Dir.empty?(saves),"visitor party or campaign changed")
    File.binwrite("Data/alola-home6027-visitor_#{species.downcase}.txt",[nonce,VISITOR,species].join(","))
  end

  def self.grant_case(saves,nonce,species,slot)
    chosen=AlolaStarterTransaction::STARTERS.index(species)
    # Do not reuse the visitor process or its loaded SaveData values.
    start_isolated_home
    need(position==[6027,4,3],"starter new game began at #{position.inspect}, expected the Alola house")
    need($player.party.empty? && EVENT.receipt.nil?,"starter new game already has party or receipt")
    need(EVENT.begin_journey(chosen==1 ? "ULTRA_MOON" : "ULTRA_SUN",nonce),
      "empty home session was refused as an Alola journey")
    physical_leg("alola-primary-home-walk.csv",saves)
    need(position==PRIMARY_SITE,"new game did not walk to the physical starter")
    script_choices([3,chosen])
    with_action(saves) do |ev|
      action(ev,:cancelled)
      need($player.party.empty? && EVENT.receipt.nil?,"cancel consumed the starter")
      action(ev,:granted)
      action(ev,:already_granted)
    end
    need(@prompts==2 && @script.empty? && $player.party.length==1 &&
      $player.party[0].species==species.to_sym && $player.party[0].level==5 &&
      EVENT.receipt["species"]==species && Dir.empty?(saves),"native gift or receipt mismatch")
    need(Game.save("File A",safe:true) && File.file?(slot),"native File A failed")
    val=SaveData.read_from_file(slot)
    need(SaveData.valid?(val) && val.fetch(:player).party.map(&:species)==[species.to_sym],"File A invalid")
    File.binwrite("Data/alola-home6027-grant_#{species.downcase}.txt",[nonce,GRANT,species].join(","))
  end

  def self.cold_case(saves,nonce,species,slot)
    need(File.file?(slot),"cold process missing scratch File A")
    bytes=File.binread(slot)
    data=SaveData.read_from_file(slot)
    need(SaveData.valid?(data),"same-sha slot invalid before cold load")
    SaveData.mark_values_as_unloaded
    previous=$player
    Game.load(data)
    need($scene.is_a?(Scene_Map) && !$player.equal?(previous) && position==PRIMARY_SITE &&
      $player.party.length==1 && $player.party[0].species==species.to_sym &&
      EVENT.receipt["species"]==species,"native cold load lost starter, position or receipt")
    script_choices([])
    with_action_after_save(saves) { |ev| action(ev,:already_granted) }
    need(@prompts==0 && $player.party.length==1 && File.binread(slot)==bytes,
      "reopening duplicated a starter or rewrote the slot")
    File.binwrite("Data/alola-home6027-reopen_#{species.downcase}.txt",[nonce,COLD,species].join(","))
  end

  # Use a second empty subdirectory as the native write-denial fence; do
  # not touch or move the one scratch File A used by the cold-load case.
  def self.with_action_after_save(saves,&block)
    empty=File.join(File.dirname(saves),"fence")
    Dir.mkdir(empty)
    with_action(empty,&block)
    need(Dir.empty?(empty),"unexpected secondary save")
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
      need($game_map.map_id==278,"baseline Kanto missing")
      need(Dir.empty?(saves) && [6027,6010].none? { |id| File.exist?("Data/Map#{id}.rxdata") },"baseline modified")
      File.binwrite("Data/alola-home6027-baseline.txt",[nonce,BASE,278].join(","))
      return
    end
    AlolaIkiSeamSaveBoundary.install!
    species=ENV.fetch("BLUE_ALOLA_STARTER")
    need(AlolaStarterTransaction::STARTERS.include?(species) && GameData::Species.try_get(species.to_sym),
      "starter species unavailable in the native engine")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    need(File.dirname(slot).downcase==saves.downcase,"File A outside runner profile")
    if phase=="visitor_#{species.downcase}" && Dir.empty?(saves)
      visitor_case(saves,nonce,species)
    elsif phase=="grant_#{species.downcase}" && Dir.empty?(saves)
      grant_case(saves,nonce,species,slot)
    elsif phase=="reopen_#{species.downcase}" && Dir.children(saves)==[File.basename(slot)]
      cold_case(saves,nonce,species,slot)
    else
      raise "unexpected phase or scratch layout"
    end
  end
end
