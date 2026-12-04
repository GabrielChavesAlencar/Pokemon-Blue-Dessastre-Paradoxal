# Hosted Windows QA only. No gameplay state, doors or saves.
module PaldeaClosedPrologueNative
  MARKER = "MAPID_PALDEA_POCO_PATH_AND_INLET_GROTTO_NATIVE_CLOSED_OK"
  EXPECTED = {
    "poco" => [8028,15,30,110,3],
    "grotto_lower" => [8029,6,26,30,3],
    "grotto_middle" => [8029,11,14,54,2],
    "grotto_upper" => [8029,25,9,26,2],
  }.freeze
  DIMS = { 8028 => [42,32], 8029 => [36,29] }.freeze
  DELTA = { 2=>[0,1], 4=>[-1,0], 6=>[1,0], 8=>[0,-1] }.freeze

  def self.need(ok,why)
    raise why unless ok
  end

  def self.position
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.step(id, factory, d, x, y, allowed)
    was=position
    dx,dy=DELTA.fetch(d)
    expected=allowed ? [id,was[1]+dx,was[2]+dy] : was
    need([id,x,y]==expected && was[0]==id && !$DEBUG && !$game_player.through &&
         !$game_temp.player_transferring && !pbMapInterpreter.running?,
         "step state drift near #{was.inspect}/#{d}")
    need($game_player.passable?(was[1],was[2],d)==allowed,
         "native mask disagrees at #{was.inspect}/#{d} expected=#{allowed}")
    $game_player.move_generic(d,true)
    deadline=System.uptime+4
    while $game_player.moving? || $game_player.jumping?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime<deadline,"native step animation timed out")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    need(position==expected && $map_factory.equal?(factory) && !$game_temp.player_transferring &&
         !pbMapInterpreter.running?,"unexpected movement: #{position.inspect} instead of #{expected.inspect}")
  end

  def self.walk(row, profile)
    label,id,sx,sy,steps,want_moved,want_denied=row
    need(EXPECTED.fetch(label)==[id,sx,sy,want_moved,want_denied] &&
         steps.length==want_moved+want_denied,"fixed proof schedule changed")
    # Load each isolated room for QA. This is not a traversal: every proof
    # movement and the return to this single seed below use engine footsteps.
    $map_factory.setup(id)
    $game_player.moveto(sx,sy)
    need(position==[id,sx,sy] && [$game_map.width,$game_map.height]==DIMS.fetch(id) &&
         $game_map.events.empty? && !$game_player.through,"wrong isolated terrain or seed")
    factory=$map_factory
    old_scene=$scene
    $scene=Scene_Map.new
    begin
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      moved=0
      denied=0
      steps.each_with_index do |(d,x,y,allowed), i|
        File.binwrite(File.join(profile,"walk-stage.txt"),"#{label}/#{i}: #{position.inspect} -> #{[x,y].inspect}")
        step(id,factory,d,x,y,allowed)
        allowed ? moved+=1 : denied+=1
      end
      need(position==[id,sx,sy] && [moved,denied]==[want_moved,want_denied],
           "ground proof did not return to the exact seed")
      "#{label}:#{moved}:#{denied}"
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old_scene
    end
  end

  def self.run
    nonce=ENV.fetch("BLUE_PALDEA_CLOSED_NONCE")
    profile=File.realpath(ENV.fetch("BLUE_PALDEA_CLOSED_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).casecmp?(profile) &&
         Dir.empty?(saves),"not a fresh isolated proof profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    proof=load_data("Data/blue-paldea-prologue-native-route.dat")
    infos=load_data("Data/MapInfos.rxdata")
    need(proof.map(&:first)==EXPECTED.keys &&
         infos.fetch(8028).name=="Poco Path" && infos.fetch(8029).name=="Inlet Grotto",
         "wrong proof inventory")
    SaveData.initialize_bootup_values
    Game.start_new
    $DEBUG=false
    $game_system.encounter_disabled=true
    $PokemonGlobal.surfing=false
    $PokemonGlobal.diving=false
    pbUpdateVehicle
    results=proof.map { |r| walk(r,profile) }
    need(Dir.empty?(saves),"terrain-only proof wrote a save")
    File.binwrite("Data/blue-paldea-prologue-pass.txt",[nonce,MARKER,*results].join(","))
    puts MARKER
  end
end
