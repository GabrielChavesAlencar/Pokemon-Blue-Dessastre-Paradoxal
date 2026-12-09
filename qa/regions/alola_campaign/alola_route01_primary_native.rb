# frozen_string_literal: true

require_relative "alola_seam_iki_diagnose"

module AlolaHomeNative
  CASE="ALOLA_ROUTE01_PRIMARY_NATIVE_TERRAIN_OK"
  BASE="ALOLA_ROUTE01_PRIMARY_STOCK_OK"
  START=[6010,8,3].freeze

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
    need(phase=="outskirts" && [6000,6027,6028,6030].none? { |id| File.exist?("Data/Map#{id}.rxdata") },
      "a neighboring map unexpectedly became available")
    route=load_data("Data/Map6010.rxdata")
    need(route.events.empty? && [route.width,route.height]==[68,65],
      "composed map bytes differ before mounting")
    $map_factory.setup(START[0])
    $game_player.moveto(*START[1..])
    old=$scene
    $scene=Scene_Map.new
    $game_system.encounter_disabled=true
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.install!
      walked=blocked=0
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        File.readlines("Data/alola-outskirts-itinerary.txt").each do |entry|
          mode,dir,x,y=entry.strip.split(",").map { |s| Integer(s,10) }
          need([0,1].include?(mode) && [2,4,6,8].include?(dir),"invalid itinerary record")
          step(dir,[6010,x,y],mode==1)
          mode==1 ? walked+=1 : blocked+=1
          need($game_map.events.empty? && $game_map.map_id==6010,"unplanned event or transfer")
        end
        need(position==START && quiet? && blocked==4 && walked==284 && Dir.empty?(saves),
          "walk, closed caps, native return or save fence failed")
      end
      File.binwrite("Data/alola-home6027-outskirts.txt",[nonce,CASE,6010,walked,blocked].join(","))
      puts CASE
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old
    end
  end
end

