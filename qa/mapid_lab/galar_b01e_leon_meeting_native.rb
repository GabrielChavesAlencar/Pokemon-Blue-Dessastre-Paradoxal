# Scratch-only Game.exe proof of one Leon action and ordinary physical return.
load "Data/galar_b01e_leon_meeting_actor.rb"
module BlueMapIDGalarLeonMeetingNative
  MARKER = "MAPID_GALAR_B01E_LEON_NATIVE_CONTACT_ROUNDTRIP_OK".freeze
  IDS = [7000,7011,7001].freeze
  NATIVE_LINKS = [[7000,"N",25,7011,"S",14],[7011,"N",17,7001,"S",16]].freeze
  GRAPH = "Data/map_connections.dat".freeze
  INPUT = "Data/blue-galar-b01e-leon-meeting-connections.txt".freeze
  TOWN = "Data/Map7001.rxdata".freeze
  VECS = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  POSTWICK_TO_SOUTH_ROUTE_ARRIVAL = "6666666666666666888888884484888888".freeze
  ROUTE_OUT = "68868886888884484888888686868888".freeze
  WEDGE_ACTOR_APPROACH = "48888888888888884".freeze
  STATION_CAP_CHECK = "4448".freeze
  WEDGE_RETURN_SOUTH = "266662222222222222226".freeze
  ROUTE_RETURN = "22224242422222262662222242224224".freeze
  POSTWICK_COURT = "22222262222222222226".freeze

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

  def self.run
    @profile = File.realpath(ENV.fetch("BLUE_GALAR_LEON_MEETING_PROFILE"))
    saves = File.realpath(File.join(@profile,"saves"))
    token = ENV.fetch("BLUE_GALAR_LEON_MEETING_NONCE")
    phase = ENV.fetch("BLUE_GALAR_LEON_MEETING_PHASE")
    need(File.basename(@profile).casecmp?("blue-mapid-galar-leon-meeting-profile") &&
         File.dirname(saves).casecmp?(@profile) && Dir.empty?(saves) &&
         token.match?(/\A[0-9a-f]{24}\z/), "not an empty isolated Leon contact profile")

    if phase == "compile"
      need(IDS.none? { |id| File.exist?("Data/Map#{id}.rxdata") } && !File.exist?(INPUT),
           "Galar overlay was mounted before the clean Kanto compile")
      File.binwrite(File.join(@profile,"baseline.txt"),[token,"prepared_without_galar"].join(","))
      return
    end
    need(phase == "walk","wrong native phase")
    initial_bytes = File.binread(TOWN)
    town = load_data(TOWN)
    infos = load_data("Data/MapInfos.rxdata")
    ext = load_data("Data/Map276.rxdata").tileset_id
    need(IDS.all? { |id|
      m = load_data("Data/Map#{id}.rxdata")
      infos.key?(id) && m.tileset_id == ext &&
        m.events.empty? && m.encounter_list.empty?
    } && [7012,7021,7022,7023,7024].none? { |id| infos.key?(id) },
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
    immutable_party = $player.party.dup
    begin
      trace("mount exactly two native seams and one inert named actor in scratch")
      Compiler.send(:compile_connections,INPUT)
      compiled = load_data(GRAPH)
      need(compiled == NATIVE_LINKS,"compiler disagreed with the two approved records")
      save_data(legacy+compiled,GRAPH)
      need(load_data(GRAPH) == legacy+NATIVE_LINKS,"native graph scope drift")
      MapFactoryHelper.clear
      need(MapFactoryHelper.mapsConnected?(7000,7011) && MapFactoryHelper.mapsConnected?(7011,7000) &&
           MapFactoryHelper.mapsConnected?(7011,7001) && MapFactoryHelper.mapsConnected?(7001,7011) &&
           !MapFactoryHelper.mapsConnected?(7001,7023),"not the intended mixed corridor")
      BlueMapIDGalarLeonMeetingActor.install_scratch_actor(town)
      save_data(town,TOWN)
      $map_factory.setup(7000)
      $game_player.moveto(12,16)
      @factory = $map_factory
      @steps = @blocked = @crossings = 0
      visit_order = [7000]
      $scene = Scene_Map.new
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      need(pos == [7000,12,16] && idle?,"unexpected initial placement")
      walk(POSTWICK_TO_SOUTH_ROUTE_ARRIVAL,[7000,25,1])
      drive(8,[7000,25,0]); drive(8,[7011,14,25]); drive(8,[7011,14,24]); visit_order << pos[0]
      walk(ROUTE_OUT,[7011,17,1])
      drive(8,[7011,17,0]); drive(8,[7001,16,29]); drive(8,[7001,16,28]); visit_order << pos[0]
      trace("reach exterior Leon on foot and dispatch exactly his inert native action")
      walk(WEDGE_ACTOR_APPROACH,[7001,14,13])
      drive(8,nil,true)
      actor_id = BlueMapIDGalarLeonMeetingActor.contact
      need(actor_id == "galar:wedgehurst:first_leon_meeting" && idle?,"unexpected actor or interpreter state")
      walk(STATION_CAP_CHECK,[7001,11,12])
      drive(8,nil,true)
      $game_player.turn_generic(8)
      need(!$game_player.check_event_trigger_there([0]) && idle?,"station accepted a service action")
      walk(WEDGE_RETURN_SOUTH,[7001,16,28])
      drive(2,[7001,16,29]); drive(2,[7011,17,0]); drive(2,[7011,17,1]); visit_order << pos[0]
      walk(ROUTE_RETURN,[7011,14,24])
      drive(2,[7011,14,25]); drive(2,[7000,25,0]); drive(2,[7000,25,1]); visit_order << pos[0]
      trace("return on foot to the existing Postwick court without a gift")
      walk(POSTWICK_COURT,[7000,27,19])
      need(@steps == 172 && @blocked == 2 && @crossings == 4 &&
           visit_order == [7000,7011,7001,7011,7000] && Dir.empty?(saves) &&
           $player.party == immutable_party,"native witness drift: steps=#{@steps} blocks=#{@blocked} seams=#{@crossings}")
    ensure
      File.binwrite(TOWN,initial_bytes)
      File.binwrite(GRAPH,original_graph)
      MapFactoryHelper.clear
      $scene.send(:disposeSpritesets) if $scene && $scene.respond_to?(:disposeSpritesets,true)
    end
    need(File.binread(TOWN) == initial_bytes &&
         File.binread(GRAPH) == original_graph,"scratch graph or event files were not restored")
    File.binwrite(File.join(@profile,"terrain.txt"),
      [token,MARKER,*visit_order,@steps,@crossings,1,@blocked,0].join(","))
  end
end
