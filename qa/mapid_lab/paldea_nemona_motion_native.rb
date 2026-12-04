# QA-only native observer; the game never calls this file outside Windows Actions.
module PaldeaNemonaMotionNative
  MARKER="MAPID_PALDEA_A04L_NEMONA_NATIVE_APPROACH_CAP_LOCKED_OK"
  EXPECTED=[[28,1],[28,0],[28,2],[[28,5],[28,4],[28,3]]].freeze

  def self.need(ok,reason)
    raise reason unless ok
  end

  def self.xy(who)
    [who.x,who.y]
  end

  def self.closed_scene
    need($game_map.map_id==8012 && !$DEBUG && !$game_player.through &&
         !$game_temp.in_battle && !$game_temp.player_transferring,
         "battle, passage, transfer, debug or wrong Area One state")
  end

  def self.step(direction,expected,allowed)
    closed_scene
    x,y=xy($game_player)
    need(!pbMapInterpreter.running? && $game_player.passable?(x,y,direction)==allowed,
         "player mask mismatch at #{[x,y].inspect}/#{direction}")
    $game_player.move_generic(direction,true)
    deadline=System.uptime+4
    while $game_player.moving? || $game_player.jumping?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime<deadline,"player footstep timeout")
    end
    closed_scene
    need(xy($game_player)==expected,"player did not physically reach #{expected.inspect}")
  end

  def self.run
    nonce=ENV.fetch("BLUE_PALDEA_A04L_NEMONA_MOTION_NONCE")
    profile=File.realpath(ENV.fetch("BLUE_PALDEA_A04L_NEMONA_MOTION_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).casecmp?(profile) &&
         Dir.empty?(saves),"wrong isolated no-save profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    plan=load_data("Data/blue-paldea-nemona-motion-native-route.dat")
    index=load_data("Data/MapInfos.rxdata")
    need(plan==EXPECTED && index.fetch(8012).name=="South Province (Area One)" &&
         [8000,8001,8002,8013,8014,8028,8029,8031].none? { |id| index.key?(id) },
         "wrong audited field plan or mounted unrelated map")
    start,cap,mark,actor_path=plan
    SaveData.initialize_bootup_values
    Game.start_new
    $DEBUG=false
    $game_system.encounter_disabled=true
    $PokemonGlobal.surfing=false
    $PokemonGlobal.diving=false
    pbUpdateVehicle
    $map_factory.setup(8012)
    $game_player.moveto(*start)
    closed_scene
    need(xy($game_player)==start && $game_map.events.keys.sort==[1,2],"wrong seed or event count")
    actor=$game_map.events.fetch(1)
    tile=$game_map.events.fetch(2)
    need(xy(actor)==actor_path.first && actor.character_name=="NPC_SV_Nemona" &&
         !actor.through && xy(tile)==mark && tile.trigger==1 && tile.through &&
         $game_map.valid?(*cap),"wrong real actor sprite, touch or cap")
    old_scene=$scene
    $scene=Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      step(8,start,false)
      need(!tile.starting && xy(actor)==actor_path.first,"cold barred tile started the scene")
      step(2,mark,true)
      need(tile.starting && !actor.starting,"motion not requested by the real touch")
      interpreter=pbMapInterpreter
      interpreter.setup_starting_event
      need(interpreter.running? && interpreter.instance_variable_get(:@event_id)==2,"wrong native trigger")
      visited=[xy(actor)]
      deadline=System.uptime+10
      while interpreter.running? || actor.move_route_forcing || $game_player.move_route_forcing
        interpreter.update
        pos=xy(actor)
        visited << pos if pos!=visited.last
        Graphics.update
        Input.update
        $game_player.update
        $scene.updateMaps
        $scene.updateSpritesets
        pos=xy(actor)
        visited << pos if pos!=visited.last
        closed_scene
        need(xy($game_player)==mark &&
             visited==actor_path[0,visited.length] && System.uptime<deadline,
             "route moved wrong character, skipped a tile, or timed out: #{visited.inspect}")
      end
      need(visited==actor_path && actor.direction==8 && $game_player.direction==2 &&
           !tile.starting && !actor.starting && !interpreter.running?,
           "the native scene did not stop facing the player: #{visited.inspect}")
      step(8,start,true)
      step(8,start,false)
      need(xy(actor)==actor_path.last && !tile.starting && Dir.empty?(saves),
           "return did not keep cap, scene state or save isolation")
      File.binwrite("Data/blue-paldea-nemona-motion-pass.txt",[nonce,MARKER,2,visited.size-1,2].join(","))
      puts MARKER
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old_scene
    end
  end
end
