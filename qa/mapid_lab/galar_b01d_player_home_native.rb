# Scratch-only Game.exe proof for a pair of invisible action triggers.
module BlueMapIDGalarPlayerHomePair
  MARKER = "MAPID_GALAR_B01D_PLAYER_HOME_NATIVE_ACTION_ROUNDTRIP_OK".freeze
  IDS = [7000,7021].freeze
  TOWN = "Data/Map7000.rxdata".freeze
  HALL = "Data/Map7021.rxdata".freeze
  POST_TO_HOME = [0,7021,12,11,8,0].freeze
  HOME_TO_POST = [0,7000,8,12,2,0].freeze
  VECS = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  POST_TO_DOOR = "44488488".freeze
  HOME_TO_FAMILY = "44488844448".freeze
  HOME_TO_BEDROOM = "266666666666666666666622666".freeze
  HOME_TO_EXIT = "4448844444444444222444".freeze
  POST_TO_WEALD = "226222244444444".freeze
  POST_TO_START = "6666666686668".freeze

  def self.need(ok,message)
    raise message unless ok
  end

  def self.trace(msg)
    puts msg
    File.binwrite(File.join(@profile,"stage.txt"),msg+"\n")
  end

  def self.pos
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.idle?
    !$DEBUG && !$game_player.through && !pbMapInterpreter.running? && !$game_temp.player_transferring &&
      $map_factory.equal?(@factory)
  end

  def self.drive(d,blocked = false)
    before = pos
    dx,dy = VECS.fetch(d)
    target = [before[0],before[1]+dx,before[2]+dy]
    need(idle? && $game_map.valid?(*target.values_at(1,2)) &&
         $game_player.passable?(before[1],before[2],d) == !blocked,
         "wrong native walking permission from #{before.inspect} facing #{d}")
    $game_player.move_generic(d,true)
    deadline = System.uptime + 4
    while $game_player.moving? || $game_player.jumping?
      Graphics.update
      Input.update
      $game_player.update
      need(System.uptime < deadline,"native movement timed out")
    end
    $scene.updateMaps
    $scene.updateSpritesets
    Graphics.update
    need(pos == (blocked ? before : target) && idle?, "wrong position after native movement")
    blocked ? @blocked += 1 : @steps += 1
  end

  def self.walk(dirs,target)
    dirs.each_char { |d| drive(Integer(d)) }
    need(pos == target,"wrong native approach: #{pos.inspect} not #{target.inspect}")
  end

  def self.event(raw,name,x,y,target)
    e = RPG::Event.new(x,y)
    e.id = 1
    e.name = name
    page = e.pages.fetch(0)
    page.graphic.character_name = ""
    page.trigger = 0
    page.through = false
    page.list = [RPG::EventCommand.new(201,0,target.dup),RPG::EventCommand.new(0,0,[])]
    need(raw.events.empty?, "local event ID would overwrite an existing event")
    raw.events[e.id] = e
  end

  def self.action(d,raw_target,destination)
    active = $game_map.events.fetch(1)
    source = pos
    dx,dy = VECS.fetch(d)
    need(idle? && active.trigger == 0 && !active.starting && !active.over_trigger? &&
         [active.x,active.y] == [source[1]+dx,source[2]+dy] &&
         !$game_player.passable?(source[1],source[2],d),
         "approach lost its isolated blocked-but-interactable player-home door")
    list = active.list
    need(list.size == 2 && list[0].code == 201 && list[0].parameters == raw_target &&
         list[1].code == 0, "action would run another command")
    $game_player.turn_generic(d)
    need($game_player.check_event_trigger_there([0]) && active.starting,
         "native Action missed the correct door")
    interpreter = pbMapInterpreter
    interpreter.setup_starting_event
    need(interpreter.running? && interpreter.instance_variable_get(:@event_id) == 1,"wrong native event selected")
    deadline = System.uptime + 8
    while interpreter.running? && !$game_temp.player_transferring
      Graphics.update
      Input.update
      interpreter.update
      need(System.uptime < deadline,"player-home Action timed out")
    end
    need($game_temp.player_transferring,"the only door did not request the confirmed native transfer")
    $scene.transfer_player
    interpreter.update while interpreter.running? && System.uptime < deadline
    need(pos == destination && $game_player.direction == raw_target[4] && idle?,
         "player-home Action arrived at #{pos.inspect}, expected #{destination.inspect}")
    @actions += 1
  end

  def self.closed_weald(d)
    drive(d,true)
    $game_player.turn_generic(d)
    need(!$game_player.check_event_trigger_there([0]) && idle?,
         "sealed Weald unexpectedly accepted an action")
    @weald_denials += 1
  end

  def self.run
    @profile = File.realpath(ENV.fetch("BLUE_GALAR_HOME_PROFILE"))
    saves = File.realpath(File.join(@profile,"saves"))
    token = ENV.fetch("BLUE_GALAR_HOME_NONCE")
    phase = ENV.fetch("BLUE_GALAR_HOME_PHASE")
    need(File.basename(@profile).casecmp?("blue-mapid-galar-player-home-profile") &&
         File.dirname(saves).casecmp?(@profile) && Dir.empty?(saves) &&
         token.match?(/\A[0-9a-f]{24}\z/), "not an empty isolated player-home test profile")
    if phase == "compile"
      need(!File.exist?(TOWN) && !File.exist?(HALL),"Galar maps appeared before verified native compile")
      File.binwrite(File.join(@profile,"baseline.txt"),[token,"prepared_without_galar"].join(","))
      return
    end
    need(phase == "walk","wrong native phase")
    initial_bytes = {TOWN=>File.binread(TOWN),HALL=>File.binread(HALL)}
    town,hall = [TOWN,HALL].map { |file| load_data(file) }
    infos = load_data("Data/MapInfos.rxdata")
    need(IDS.all? { |id| infos.key?(id) } && [7001,7011,7012,7022,7023,7024].none? { |id| infos.key?(id) } &&
         town.tileset_id == load_data("Data/Map276.rxdata").tileset_id &&
         hall.tileset_id == load_data("Data/Map278.rxdata").tileset_id &&
         [town,hall].all? { |m| m.events.empty? && m.encounter_list.empty? },
         "another Galar branch, wrong palette or pre-existing player-home event is mounted")
    original_graph = File.binread("Data/map_connections.dat")
    need(load_data("Data/map_connections.dat").none? { |row| !(row.values_at(0,3)&IDS).empty? },
         "player home must not already have a map adjacency")
    $DEBUG = false
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new
    $game_system.encounter_disabled = true
    trace("install two invisible local actions in the disposable copy")
    begin
      # The authored door is passable art; give this probe a real closed
      # façade at the same coordinate, not an override of engine passage.
      palette = load_data("Data/Tilesets.rxdata").fetch(town.tileset_id)
      need(town.data[8,11,1] == 1993 && (palette.passages[1992] & 15) == 15,
           "exact exterior façade tile or borrowed solid tile changed")
      town.data[8,11,1] = 1992
      event(town,"QA player home action",8,11,POST_TO_HOME)
      event(hall,"QA Postwick action",12,12,HOME_TO_POST)
      save_data(town,TOWN)
      save_data(hall,HALL)
      $map_factory.setup(7000)
      $game_player.moveto(12,16)
      @factory = $map_factory
      @steps = @blocked = @actions = @weald_denials = 0
      $scene = Scene_Map.new
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      need(pos == [7000,12,16] && idle?, "unexpected Postwick start")
      walk(POST_TO_DOOR,[7000,8,12]); drive(8,true)
      trace("native action from Postwick into the player's home")
      action(8,POST_TO_HOME,[7021,12,11])
      walk(HOME_TO_FAMILY,[7021,5,7])
      walk(HOME_TO_BEDROOM,[7021,29,10])
      walk(HOME_TO_EXIT,[7021,12,11]); drive(2,true)
      trace("native return action to Postwick; forest remains denied")
      action(2,HOME_TO_POST,[7000,8,12])
      walk(POST_TO_WEALD,[7000,1,18]); closed_weald(4)
      walk(POST_TO_START,[7000,12,16])
      need(@steps == 96 && @blocked == 3 && @actions == 2 && @weald_denials == 1 && Dir.empty?(saves),
           "player home proof changed the expected movement, limits or saves")
    ensure
      initial_bytes.each { |file,bytes| File.binwrite(file,bytes) }
      $scene.send(:disposeSpritesets) if $scene && $scene.respond_to?(:disposeSpritesets,true)
    end
    need(initial_bytes.all? { |file,bytes| File.binread(file) == bytes } &&
         File.binread("Data/map_connections.dat") == original_graph,
         "scratch event maps or untouched connection graph changed")
    File.binwrite(File.join(@profile,"terrain.txt"),
      [token,MARKER,7000,7021,7000,@steps,@actions,@blocked,@weald_denials,0].join(","))
  end
end
