# Scratch-only Game.exe proof for a pair of invisible action triggers.
module BlueMapIDGalarOpeningCombined
  MARKER = "MAPID_GALAR_B01C_COMBINED_OPENING_NATIVE_ROUNDTRIP_OK".freeze
  IDS = [7000,7011,7001,7023].freeze
  NATIVE_LINKS = [[7000,"N",25,7011,"S",14],[7011,"N",17,7001,"S",16]].freeze
  GRAPH = "Data/map_connections.dat".freeze
  INPUT = "Data/blue-galar-opening-combined-connections.txt".freeze
  TOWN = "Data/Map7001.rxdata".freeze
  HALL = "Data/Map7023.rxdata".freeze
  TOWN_TO_HALL = [0,7023,13,16,8,0].freeze
  HALL_TO_TOWN = [0,7001,11,12,2,0].freeze
  VECS = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  P_FOREST = "2444244444444".freeze
  P_NORTH = "86686686866886666888868888886666666866666".freeze
  R_NORTH = "88888686868888884448888886868886".freeze
  W_FRONT = "888888888888888844444".freeze
  HALL_TO_TICKET = "4888888444444448".freeze
  HALL_TO_SHOP = "666666666666666666".freeze
  HALL_TO_GATE = "4448888844444".freeze
  HALL_TO_EXIT = "442222222222226".freeze
  TOWN_NORTH = "6666668868888888886".freeze
  W_SOUTH = "222222222222442222222222222224".freeze
  R_SOUTH = "22224242422222262662222242224224".freeze
  P_HOME = "2222224444422224444222224444".freeze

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

  def self.drive(d,want = nil,blocked = false)
    before = pos
    dx,dy = VECS.fetch(d)
    local_target = [before[0],before[1]+dx,before[2]+dy]
    want ||= local_target
    cross = before[0] != want[0]
    need(idle? && $game_map.valid?(*local_target.values_at(1,2)) != cross &&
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
    need(pos == (blocked ? before : want) && idle?, "wrong position after native movement")
    if blocked
      @blocked += 1
    else
      @steps += 1
      @crossings += 1 if cross
    end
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
         "approach lost its isolated blocked-but-interactable station door")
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
      need(System.uptime < deadline,"station Action timed out")
    end
    need($game_temp.player_transferring,"the only door did not request the confirmed native transfer")
    $scene.transfer_player
    interpreter.update while interpreter.running? && System.uptime < deadline
    need(pos == destination && $game_player.direction == raw_target[4] && idle?,
         "station Action arrived at #{pos.inspect}, expected #{destination.inspect}")
    @actions += 1
  end

  def self.closed_service(d)
    drive(d,nil,true)
    $game_player.turn_generic(d)
    need(!$game_player.check_event_trigger_there([0]) && idle?,
         "ticket, shop or train counter unexpectedly accepted an action")
    @no_services += 1
  end

  def self.run
    @profile = File.realpath(ENV.fetch("BLUE_GALAR_OPENING_PROFILE"))
    saves = File.realpath(File.join(@profile,"saves"))
    token = ENV.fetch("BLUE_GALAR_OPENING_NONCE")
    phase = ENV.fetch("BLUE_GALAR_OPENING_PHASE")
    need(File.basename(@profile).casecmp?("blue-mapid-galar-opening-combined-profile") &&
         File.dirname(saves).casecmp?(@profile) && Dir.empty?(saves) &&
         token.match?(/\A[0-9a-f]{24}\z/), "not an empty isolated station test profile")

    if phase == "compile"
      need(IDS.none? { |id| File.exist?("Data/Map#{id}.rxdata") } && !File.exist?(INPUT),
           "Galar overlay was mounted before the clean Kanto compile")
      File.binwrite(File.join(@profile,"baseline.txt"),[token,"prepared_without_galar"].join(","))
      return
    end
    need(phase == "walk","wrong native phase")
    initial_bytes = {TOWN=>File.binread(TOWN),HALL=>File.binread(HALL)}
    town,hall = [TOWN,HALL].map { |file| load_data(file) }
    infos = load_data("Data/MapInfos.rxdata")
    ext = load_data("Data/Map276.rxdata").tileset_id
    interior = load_data("Data/Map278.rxdata").tileset_id
    need(IDS.all? { |id|
      m = load_data("Data/Map#{id}.rxdata")
      infos.key?(id) && m.tileset_id == (id == 7023 ? interior : ext) &&
        m.events.empty? && m.encounter_list.empty?
    } && [7012,7021,7022,7024].none? { |id| infos.key?(id) },
         "another Galar branch, wrong palette or pre-existing event was mounted")
    original_graph = File.binread(GRAPH)
    legacy = load_data(GRAPH)
    need(legacy.is_a?(Array) && legacy.none? { |row| !(row.values_at(0,3)&IDS).empty? },
         "existing native graph already uses a fixture ID")
    $DEBUG = false
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    SaveData.initialize_bootup_values
    Game.start_new
    $game_system.encounter_disabled = true
    begin
      trace("mount exactly two native seams and two invisible actions in sandbox")
      Compiler.send(:compile_connections,INPUT)
      compiled = load_data(GRAPH)
      need(compiled == NATIVE_LINKS,"compiler disagreed with the two approved records")
      save_data(legacy+compiled,GRAPH)
      need(load_data(GRAPH) == legacy+NATIVE_LINKS,"native graph scope drift")
      MapFactoryHelper.clear
      need(MapFactoryHelper.mapsConnected?(7000,7011) && MapFactoryHelper.mapsConnected?(7011,7000) &&
           MapFactoryHelper.mapsConnected?(7011,7001) && MapFactoryHelper.mapsConnected?(7001,7011) &&
           !MapFactoryHelper.mapsConnected?(7001,7023),"not the intended mixed corridor")
      event(town,"QA hall action",11,11,TOWN_TO_HALL)
      event(hall,"QA street action",13,17,HALL_TO_TOWN)
      save_data(town,TOWN)
      save_data(hall,HALL)
      $map_factory.setup(7000)
      $game_player.moveto(12,16)
      @factory = $map_factory
      @steps = @blocked = @actions = @no_services = @crossings = 0
      $scene = Scene_Map.new
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      need(pos == [7000,12,16] && idle?,"unexpected first placement")
      trace("Postwick forest remains sealed; walk north")
      walk(P_FOREST,[7000,1,18]); drive(4,nil,true)
      walk(P_NORTH,[7000,25,1])
      trace("ordinary movement from Postwick to Route 1 and Wedgehurst")
      drive(8,[7000,25,0]); drive(8,[7011,14,25]); drive(8,[7011,14,24])
      walk(R_NORTH,[7011,17,1])
      drive(8,[7011,17,0]); drive(8,[7001,16,29]); drive(8,[7001,16,28])
      trace("native bridge and action through the station facade")
      walk(W_FRONT,[7001,11,12]); drive(8,nil,true)
      action(8,TOWN_TO_HALL,[7023,13,16])
      trace("walk the hall; no ticket, shop or train actions")
      walk(HALL_TO_TICKET,[7023,4,9]); closed_service(8)
      walk(HALL_TO_SHOP,[7023,22,9]); closed_service(8)
      walk(HALL_TO_GATE,[7023,14,4]); closed_service(8)
      walk(HALL_TO_EXIT,[7023,13,16]); drive(2,nil,true)
      action(2,HALL_TO_TOWN,[7001,11,12])
      trace("Rota 2 sealed; return across both map seams")
      walk(TOWN_NORTH,[7001,19,1]); closed_service(8)
      walk(W_SOUTH,[7001,16,28])
      drive(2,[7001,16,29]); drive(2,[7011,17,0]); drive(2,[7011,17,1])
      walk(R_SOUTH,[7011,14,24])
      drive(2,[7011,14,25]); drive(2,[7000,25,0]); drive(2,[7000,25,1])
      walk(P_HOME,[7000,12,16])
      need(@steps == 290 && @blocked == 7 && @actions == 2 && @no_services == 4 &&
           @crossings == 4 && Dir.empty?(saves),"native totals or save isolation changed: steps=#{@steps} blockers=#{@blocked} actions=#{@actions} services=#{@no_services} crossings=#{@crossings} files=#{Dir.children(saves).size} autosave_steps=#{$player.autosave_steps.inspect}")
    ensure
      initial_bytes.each { |file,bytes| File.binwrite(file,bytes) }
      File.binwrite(GRAPH,original_graph)
      MapFactoryHelper.clear
      $scene.send(:disposeSpritesets) if $scene && $scene.respond_to?(:disposeSpritesets,true)
    end
    need(initial_bytes.all? { |file,bytes| File.binread(file) == bytes } &&
         File.binread(GRAPH) == original_graph,"scratch graph or event files were not restored")
    File.binwrite(File.join(@profile,"terrain.txt"),
      [token,MARKER,7000,7011,7001,7023,7001,7011,7000,@steps,@crossings,@actions,@blocked,@no_services,0].join(","))
  end
end
