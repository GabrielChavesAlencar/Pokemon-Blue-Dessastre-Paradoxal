# frozen_string_literal: true

require_relative "alola_seam_iki_diagnose"

module AlolaHomeNative
  CASE="ALOLA_AL01F_HOME_ROUTE01_NATIVE_ROUNDTRIP_OK"
  BASE="ALOLA_AL01F_STOCK_BASELINE_OK"
  HOME_LANDING=[6027,11,13].freeze
  HOME_TOUCH=[6027,11,14].freeze
  ROUTE_LANDING=[6010,31,24].freeze
  ROUTE_TOUCH=[6010,32,24].freeze

  def self.need(condition, text)
    raise text unless condition
  end

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  def self.quiet?
    !$game_player.moving? && !$game_player.jumping? && !$game_temp.player_transferring &&
      !pbMapInterpreter.running? && !$game_map.events.values.any?(&:starting)
  end

  def self.step(direction, dest, allowed=true)
    old=position
    need(quiet? && !$game_player.through,"unstable movement before #{old.inspect}")
    need($game_player.passable?(old[1],old[2],direction)==allowed,
         "engine collision mismatch from #{old.inspect}/#{direction}")
    $game_player.move_generic(direction,true)
    deadline=System.uptime+12
    quiet_ticks=0
    loop do
      Graphics.update
      Input.update
      $scene.update
      need(System.uptime<deadline,"expected #{dest.inspect}; actual #{position.inspect}")
      quiet_ticks=position==dest && quiet? ? quiet_ticks+1 : 0
      break if quiet_ticks>=3
    end
  end

  def self.touch
    owner,live,point=@active
    need(@touches==0 && owner.equal?($game_map) && owner.events[live.id].equal?(live) &&
      pbMapInterpreter.running? && pbMapInterpreter.get_self.equal?(live) &&
      position==point && live.trigger==1,"foreign or premature seam event")
    @touches+=1
  end

  def self.cross(trigger_pos, walk_direction, destination, facing)
    owner=$game_map
    need(owner.events.empty? && @active.nil? && trigger_pos[0]==owner.map_id,"seam not isolated")
    event=RPG::Event.new(*trigger_pos[1..])
    event.id=1
    event.name="Alola QA - passagem da casa"
    page=event.pages.fetch(0)
    page.through=true
    page.trigger=1
    page.list=[RPG::EventCommand.new(355,0,["AlolaHomeNative.touch"]),
      RPG::EventCommand.new(201,0,[0,*destination,facing,0]),RPG::EventCommand.new(0,0,[])]
    live=Game_Event.new(owner.map_id,event,owner)
    owner.events[live.id]=live
    @touches=0
    @active=[owner,live,trigger_pos]
    step(walk_direction,destination)
    need(@touches==1 && $game_player.direction==facing && $game_map.events.empty?,
         "missing touch, incorrect facing or return overlapped")
  ensure
    if live
      need(owner.events[live.id].equal?(live),"ownership changed before cleanup")
      owner.events.delete(live.id)
    end
    @active=nil
  end

  def self.run
    nonce=ENV.fetch("BLUE_ALOLA_HOME6027_NONCE")
    profile=File.realpath(ENV.fetch("BLUE_ALOLA_HOME6027_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase==profile.downcase &&
         Dir.empty?(saves),"not an empty disposable profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new
    need($game_map.map_id==278 && !GameData::Species.try_get(:BULBASAUR).nil?,"Kanto baseline missing")
    phase=ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    if phase=="baseline"
      need([6027,6010].none? { |id| File.exist?("Data/Map#{id}.rxdata") },"Alola in baseline")
      File.binwrite("Data/alola-home6027-baseline.txt",[nonce,BASE,278].join(","))
      return
    end
    need(phase=="seam" && [6000,6028].none? { |id| File.exist?("Data/Map#{id}.rxdata") },
         "Iki or Mahalo activated unexpectedly")
    home=load_data("Data/Map6027.rxdata")
    route=load_data("Data/Map6010.rxdata")
    need(home.events.empty? && route.events.empty? && [home.width,home.height,route.width,route.height]==[22,16,34,29],
         "map bytes differ before mounting")
    $map_factory.setup(HOME_LANDING[0])
    $game_player.moveto(*HOME_LANDING[1..])
    old=$scene
    $scene=Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.install!
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        step(2,HOME_TOUCH)
        step(2,HOME_TOUCH,false)
        step(8,HOME_LANDING)
        cross(HOME_TOUCH,2,ROUTE_LANDING,4)
        step(6,ROUTE_TOUCH)
        step(6,ROUTE_TOUCH,false)
        step(4,ROUTE_LANDING)
        need(!$game_player.passable?(7,1,8) && quiet?,"northern Iki cap opened")
        cross(ROUTE_TOUCH,6,HOME_LANDING,8)
        need(position==HOME_LANDING && quiet? && @active.nil? && $game_map.events.empty? && Dir.empty?(saves),
             "home-return or untouched saves failed")
      end
      File.binwrite("Data/alola-home6027-seam.txt",[nonce,CASE,6027,6010,2,3].join(","))
      puts CASE
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old
    end
  end
end
