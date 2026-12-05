# AL01k runner-only native validation, not loaded by the installed game.
require_relative "alola_seam_iki_diagnose"
module AlolaTrainersSchoolNative
  MARKER="MAPID_ALOLA_AL01K_SCHOOL_OUTER_NATIVE_TERRAIN_OK"
  BASELINE="MAPID_ALOLA_AL01K_SCHOOL_SCRATCH_BASELINE_OK"
  ID=6030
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

  def self.go_to(x, y)
    while position[1] != x
      direction = position[1] < x ? 6 : 4
      step(direction, [ID, position[1] + (direction == 6 ? 1 : -1), position[2]])
    end
    while position[2] != y
      direction = position[2] < y ? 2 : 8
      step(direction, [ID, position[1], position[2] + (direction == 2 ? 1 : -1)])
    end
  end

  def self.run
    nonce=ENV.fetch("BLUE_ALOLA_SCHOOL6030_NONCE")
    profile=File.realpath(ENV.fetch("BLUE_ALOLA_SCHOOL6030_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).downcase==profile.downcase &&
         Dir.empty?(saves),"not an empty disposable Windows profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new
    need($data_system.start_map_id==278 && $game_map.map_id==278 &&
         !GameData::Species.try_get(:BULBASAUR).nil?,"compiled Kanto baseline missing")
    $map_factory.setup(276)
    need(position[0]==276 && [$game_map.width,$game_map.height]==[50,20],"Pallet tileset owner missing")
    palette=load_data("Data/Map276.rxdata").tileset_id
    phase=ENV.fetch("BLUE_ALOLA_SCHOOL6030_PHASE")
    if phase=="baseline"
      need(!File.exist?("Data/Map6030.rxdata") && Dir.empty?(saves),"School mounted during baseline")
      File.binwrite("Data/blue-alola-school6030-baseline.txt",[nonce,BASELINE,276,278].join(","))
      return
    end
    need(phase=="route" && File.exist?("Data/Map6030.rxdata") &&
         [6000,6001,6010,6028,6029,6031].none? { |i| File.exist?("Data/Map#{i}.rxdata") },
         "unexpected neighbor/interior substitution or missing native phase")
    native=load_data("Data/Map6030.rxdata")
    need(native.tileset_id==palette && native.events.empty?,"authored School event or palette drift")
    $map_factory.setup(ID)
    $game_player.moveto(17,27) # initial disposable spawn only; every later step is native
    need(position==[ID,17,27] && [$game_map.width,$game_map.height]==[36,29] &&
         $game_map.events.empty?,"engine did not load sealed authored School")
    @factory=$map_factory
    @walk=@blocked=0
    visits=File.readlines("Data/blue-alola-school6030-itinerary.txt",chomp:true)
    need(visits.length==17,"wrong pinned movement recipe")
    old_scene=$scene
    $scene=Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.install!
      fence=AlolaIkiSeamSaveBoundary::Fence.new(saves)
      AlolaIkiSeamSaveBoundary.with(fence) do
        visits.each do |line|
          if line.match?(/\AM [0-9]+ [0-9]+\z/)
            x,y=line.split.drop(1).map { |v| Integer(v,10) }
            need(x.between?(1,34) && y.between?(1,27) &&
                 [position[1]==x,position[2]==y].count(true)==1,"recipe has diagonal or nonwalk step")
            go_to(x,y)
          elsif line.match?(/\AB [268]\z/)
            step(Integer(line.split.last,10),position,false)
          else
            raise "malformed native itinerary operation"
          end
        end
      end
      need(@walk==106 && @blocked==3 && position==[ID,17,27] && $game_map.events.empty? &&
           !$game_temp.player_transferring && Dir.empty?(saves),"native totals, caps or save isolation changed")
      File.binwrite("Data/blue-alola-school6030-pass.txt",[nonce,MARKER,ID,@walk,@blocked].join(","))
      puts MARKER
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old_scene
    end
  end
end
