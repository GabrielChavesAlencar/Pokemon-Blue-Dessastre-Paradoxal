# frozen_string_literal: true
# Hosted QA only. Reuse the previous Alola save guard; no files may be saved.
require_relative "alola_seam_iki_diagnose"

module AlolaHomeNative
  ID = 6027
  CASE = "ALOLA_AL01E_HOME_6027_NATIVE_WALK_OK"
  BASE = "ALOLA_AL01E_STOCK_BASELINE_OK"
  def self.need(ok, message)
    raise message unless ok
  end

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  def self.step(direction, expect, allowed = true)
    before = position
    need(before[0] == ID && !$game_player.through && !$game_temp.player_transferring,
         "native state drift before #{before.inspect}")
    need($game_player.passable?(before[1], before[2], direction) == allowed,
         "unexpected engine passage #{before.inspect}/#{direction}")
    $game_player.move_generic(direction, true)
    deadline = System.uptime + 4
    while $game_player.moving? || $game_player.jumping?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime < deadline, "native motion timed out")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    need(position == expect && $map_factory.equal?(@factory) && !$game_temp.player_transferring &&
         !pbMapInterpreter.running?, "native movement expected #{expect.inspect}, got #{position.inspect}")
    allowed ? @walk += 1 : @blocked += 1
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
    need($data_system.start_map_id==278 && $game_map.map_id==278 &&
         !GameData::Species.try_get(:BULBASAUR).nil?,"compiled Kanto baseline missing")
    phase=ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    if phase=="baseline"
      need(!File.exist?("Data/Map6027.rxdata") && Dir.empty?(saves),"home mounted during baseline")
      File.binwrite("Data/alola-home6027-baseline.txt",[nonce,BASE,278].join(","))
      return
    end
    need(phase=="walk" && !File.exist?("Data/Map6010.rxdata"),"unexpected Route 1 replacement")
    native=load_data("Data/Map6027.rxdata")
    need(native.tileset_id==load_data("Data/Map278.rxdata").tileset_id &&
         native.events.empty?,"home source owner/event mismatch")
    $map_factory.setup(ID)
    $game_player.moveto(4,3) # only synthetic initial placement; all following movement is native
    need(position==[ID,4,3] && [$game_map.width,$game_map.height]==[22,16],
         "engine failed to load home")
    @factory=$map_factory
    @walk=@blocked=0
    old_scene=$scene
    $scene=Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.install!
      fence=AlolaIkiSeamSaveBoundary::Fence.new(saves)
      AlolaIkiSeamSaveBoundary.with(fence) do
        File.readlines("Data/alola-home6027-itinerary.txt",chomp:true).each do |line|
          need(line.match?(/\A[01] [2468] [0-9]+ [0-9]+\z/),"malformed move")
          allow,direction,x,y=line.split.map { |v| Integer(v,10) }
          step(direction,[ID,x,y],allow==1)
        end
      end
      need(@walk>37 && @blocked==3 && position==[ID,4,3] &&
           $game_map.events.empty? && Dir.empty?(saves),"round trip, blockers or saves drifted")
      File.binwrite("Data/alola-home6027-walk.txt",[nonce,CASE,ID,@walk,@blocked].join(","))
      puts CASE
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old_scene
    end
  end
end
