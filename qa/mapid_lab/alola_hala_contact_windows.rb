# AL01ag: runner-only Hala contact, never loaded by the installed game.
require_relative "alola_seam_iki_diagnose"
module AlolaHalaContactNative
  MARKER="MAPID_ALOLA_AL01AG_HALA_IKI_CONTACT_NATIVE_OK"
  BASELINE="MAPID_ALOLA_AL01AG_HALA_KANTO_BASELINE_OK"
  ID=6000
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
    nonce=ENV.fetch("BLUE_ALOLA_HALA6000_NONCE")
    profile=File.realpath(ENV.fetch("BLUE_ALOLA_HALA6000_PROFILE"))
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
    phase=ENV.fetch("BLUE_ALOLA_HALA6000_PHASE")
    if phase=="baseline"
      need(!File.exist?("Data/Map6000.rxdata") && Dir.empty?(saves),"Iki mounted during baseline")
      File.binwrite("Data/blue-alola-hala6000-baseline.txt",[nonce,BASELINE,276,278].join(","))
      return
    end
    need(phase=="route" && File.exist?("Data/Map6000.rxdata") &&
         [6001,6010,6028,6029,6030,6031].none? { |i| File.exist?("Data/Map#{i}.rxdata") },
         "unexpected neighbor/interior substitution or missing route phase")
    native=load_data("Data/Map6000.rxdata")
    need(native.tileset_id==palette && native.events.keys==[1],"wrong authored map or palette")
    e=native.events[1]
    need(e.x==15 && e.y==15 && e.pages.length==1,"fixture actor or geometry moved")
    page=e.pages[0]
    need(page.trigger==0 && page.graphic.character_name=="NPC_FRLG_Gentleman" &&
         page.graphic.direction==4 && page.list.length==1 && page.list[0].code==0,
         "fixture fallback identity or action altered")
    $map_factory.setup(ID)
    $game_player.moveto(14,25) # first disposable placement only
    need(position==[ID,14,25] && [$game_map.width,$game_map.height]==[29,27] &&
         $game_map.events.keys==[1],"engine did not load exactly one fixture actor")
    actor=$game_map.events[1]
    need(actor.x==15 && actor.y==15 && actor.direction==4 &&
         actor.character_name=="NPC_FRLG_Gentleman" && !actor.through &&
         File.file?("Graphics/Characters/NPC_FRLG_Gentleman.png"),"stock walking actor not bound natively")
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
        step(2,position,false) # sealed southern terrain edge
        go_to(14,15)
        step(6,position,false) # actor remains an actual obstacle (not through)
        need($game_player.direction==6 && !pbMapInterpreter.running? &&
             actor.direction==4,"contact did not reach a face-to-face inert state")
        go_to(14,13)
        go_to(14,15)
        go_to(14,25)
      end
      need(@walk==24 && @blocked==2 && position==[ID,14,25] &&
           $game_map.events.keys==[1] && actor.equal?($game_map.events[1]) &&
           !pbMapInterpreter.running? && !$game_temp.player_transferring && Dir.empty?(saves),
           "native totals, caps, stock actor or save isolation changed")
      File.binwrite("Data/blue-alola-hala6000-pass.txt",[nonce,MARKER,ID,@walk,@blocked,1].join(","))
      puts MARKER
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old_scene
    end
  end
end
