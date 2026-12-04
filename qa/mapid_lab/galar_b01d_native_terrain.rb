# For the parked Galar hosted sandbox only. No warp, service or save is added.
module BlueMapIDGalarB01dTerrain
  MAPS = [7021,7022].freeze
  MARKER = "MAPID_GALAR_B01D_NATIVE_SEALED_TERRAIN_OK".freeze
  VECTORS = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  SCENARIOS = [
    [7021,[34,13],[12,11],72,2,[
      ["vestibule",[12,11],"",[2,[12,12]]],
      ["family",[5,7],"44488844448",nil],
      ["kitchen",[20,7],"666666666666666",nil],
      ["bedroom",[29,10],"266666622666",nil],
      ["north_furnishing",[12,2],"4448844444444444444888888",[8,[12,1]]],
      ["return",[12,11],"222222222",nil],
    ]],
    [7022,[35,26],[33,17],84,3,[
      ["postwick",[33,17],"",[6,[34,17]]],
      ["east_bank",[21,16],"4444444444448",nil],
      ["bridge",[19,16],"44",[8,[19,15]]],
      ["west_bank",[17,16],"44",nil],
      ["north_bend",[8,11],"44444444488888",nil],
      ["fog_boundary",[7,1],"48888888888",[8,[7,0]]],
      ["return",[33,17],"222222222222226226666666666666666666666666",nil],
    ]],
  ].freeze

  def self.need(ok,message)
    raise message unless ok
  end

  def self.pos
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.trace(profile,message)
    puts message
    File.binwrite(File.join(profile,"stage.txt"),message + "\n")
  end

  def self.animate
    deadline = System.uptime + 4
    while $game_player.moving? || $game_player.jumping?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime < deadline,"native motion did not settle")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    Graphics.update
  end

  def self.step(direction, cap = nil)
    before = pos
    mid,x,y = before
    dx,dy = VECTORS.fetch(direction)
    target = [x+dx,y+dy]
    blocked = !cap.nil?
    need($game_map.valid?(*target) && (!blocked || target == cap) && !$DEBUG && !$game_player.through,
         "native step is outside its planned test or mode")
    need($game_player.passable?(x,y,direction) == !blocked,
         "incorrect native passage for #{before.inspect}/#{direction}, expected blocked=#{blocked}")
    $game_player.move_generic(direction,true)
    animate
    expected = blocked ? before : [mid,*target]
    need(pos == expected && $map_factory.equal?(@factory) && !$game_temp.player_transferring &&
         !pbMapInterpreter.running?, "unexpected move/transfer #{pos.inspect}, wanted #{expected.inspect}")
    blocked ? @blocks += 1 : @steps += 1
  end

  def self.run
    profile = File.realpath(ENV.fetch("BLUE_GALAR_B01D_PROFILE"))
    saves = File.realpath(File.join(profile,"saves"))
    nonce = ENV.fetch("BLUE_GALAR_B01D_NONCE")
    mode = ENV.fetch("BLUE_GALAR_B01D_PHASE")
    need(File.basename(profile).casecmp?("blue-mapid-galar-b01d-profile") &&
         File.dirname(saves).casecmp?(profile) && Dir.empty?(saves) &&
         nonce.match?(/\A[0-9a-f]{24}\z/), "not an empty disposable native profile")

    if mode == "compile"
      need(MAPS.none? { |id| File.exist?("Data/Map#{id}.rxdata") }, "Galar was mounted before the clean compile")
      File.binwrite(File.join(profile,"baseline.txt"),[nonce,"prepared_without_galar"].join(","))
      return
    end
    need(mode == "walk","unexpected native phase")
    $DEBUG = false
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new
    $game_system.encounter_disabled = true
    result = []
    SCENARIOS.each do |id,size,start,expected_steps,expected_blocks,waypoints|
      trace(profile,"loading terrain #{id}")
      raw = load_data("Data/Map#{id}.rxdata")
      infos = load_data("Data/MapInfos.rxdata")
      tilesets = load_data("Data/Tilesets.rxdata")
      donor = load_data(id == 7021 ? "Data/Map278.rxdata" : "Data/Map276.rxdata")
      need(infos.key?(id) && raw.tileset_id == donor.tileset_id && raw.events.empty? &&
           raw.encounter_list.empty?, "wrong native map/tileset or unexpectedly active scene")
      $map_factory.setup(id)
      $game_player.moveto(*start)
      @factory = $map_factory
      need(pos == [id,*start] && [$game_map.width,$game_map.height] == size &&
           $game_map.tileset_name == tilesets.fetch(raw.tileset_id).tileset_name &&
           $game_map.events.empty?, "wrong native map identity")
      $scene = Scene_Map.new
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      @steps = @blocks = 0
      begin
        waypoints.each do |name,xy,steps,cap|
          trace(profile,"#{id} -> #{name}")
          steps.each_char { |direction| step(Integer(direction)) }
          need(pos == [id,*xy], "wrong native waypoint #{name}")
          step(*cap) unless cap.nil?
        end
        need(pos == [id,*start] && @steps == expected_steps && @blocks == expected_blocks,
             "native walk did not return or counts differ")
      ensure
        $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      end
      result.concat([id,@steps,@blocks])
      puts "MAPID_GALAR_SEALED_TERRAIN #{id} moves=#{@steps} blocks=#{@blocks}"
    end
    need(Dir.empty?(saves),"terrain-only workflow created a save")
    File.binwrite(File.join(profile,"terrain.txt"),[nonce,MARKER,*result].join(","))
  end
end
