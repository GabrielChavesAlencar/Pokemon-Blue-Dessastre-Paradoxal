# Scratch-only Game.exe proof of one Leon action and ordinary physical return.
load "Data/galar_b01e_leon_meeting_actor.rb"
load "Data/galar_b01e_starter_scratch.rb"
module BlueMapIDGalarStarterNative
  MARKER = "MAPID_GALAR_B01E_STARTER_NATIVE_SCRATCH_OK".freeze
  IDS = [7000,7011,7001].freeze
  NATIVE_LINKS = [[7000,"N",25,7011,"S",14],[7011,"N",17,7001,"S",16]].freeze
  GRAPH = "Data/map_connections.dat".freeze
  INPUT = "Data/blue-galar-b01e-starter-connections.txt".freeze
  TOWN = "Data/Map7001.rxdata".freeze
  POST = "Data/Map7000.rxdata".freeze
  OFFER_SCRIPT = "BlueMapIDGalarStarterNative.court_menu".freeze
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
      if cross
        @crossings += 1
        need(@starter.observe_native_crossing(before,pos),"wrong same-session seam")
      end
    end
  end

  def self.walk(dirs,target)
    dirs.each_char { |d| drive(Integer(d)) }
    need(pos == target,"wrong native approach: #{pos.inspect} not #{target.inspect}")
  end

  def self.install_court_actor(raw)
    need(raw.width == 36 && raw.height == 26 && raw.events.empty? && raw.encounter_list.empty?,
         "court actor must not replace a preexisting Postwick event")
    e = RPG::Event.new(27,18)
    e.name = "QA Leon starter court"
    e.id = 1
    p = e.pages.fetch(0)
    p.graphic.character_name = BlueMapIDGalarLeonMeetingActor::GRAPHIC
    p.graphic.direction = 2
    p.direction_fix = true
    p.trigger = 0
    p.through = false
    p.list = [RPG::EventCommand.new(355,0,[OFFER_SCRIPT]),RPG::EventCommand.new(0,0,[])]
    raw.events[e.id] = e
  end

  def self.court_menu
    @answer = @starter.offer do |phase|
      key = [@mode,phase]
      next if @shown.include?(key)
      @shown << key
      File.binwrite(File.join(@profile,"menu-#{phase}.txt"),[@token,@mode,phase].join(","))
    end
  end

  def self.court_action
    need(idle? && pos == [7000,27,19],"court Action was not made at the proven location")
    actor = $game_map.events.fetch(1)
    need([actor.x,actor.y] == [27,18] && actor.character_name == "NPC_SWSH_Leon" &&
         actor.trigger == 0 && !actor.over_trigger? && actor.list.map(&:code) == [355,0] &&
         actor.list[0].parameters == [OFFER_SCRIPT] && !$game_player.passable?(27,19,8),
         "unexpected court actor")
    @answer = nil
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && actor.starting,"court Action did not reach Leon")
    i = pbMapInterpreter
    i.setup_starting_event
    need(i.running? && i.instance_variable_get(:@event_id) == 1,"wrong court event")
    deadline = System.uptime + 50
    while i.running? && System.uptime < deadline
      Graphics.update
      Input.update
      i.update
    end
    need(idle? && pos == [7000,27,19] && @answer.is_a?(Symbol),"court actor failed to finish")
    @answer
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
    need(["deny","full","grant"].include?(phase),"wrong native phase")
    @mode,@token,@shown = phase,token,[]
    initial = {TOWN=>File.binread(TOWN),POST=>File.binread(POST)}
    town,post = [TOWN,POST].map { |p| load_data(p) }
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
    if phase == "full"
      need($player.party.empty?,"unexpected initial party in full-party proof")
      6.times { $player.party << Pokemon.new(:PIKACHU,7) }
    end
    immutable_party = $player.party.dup
    owned_before = [:GROOKEY,:SCORBUNNY,:SOBBLE].map { |id| $player.pokedex.owned?(id) }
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
      install_court_actor(post)
      save_data(post,POST)
      $map_factory.setup(7000)
      if phase == "deny"
        $game_player.moveto(27,19)
      else
        $game_player.moveto(12,16)
      end
      @factory = $map_factory
      @starter = BlueMapIDGalarStarterScratch::Session.new($player,@factory)
      @steps = @blocked = @crossings = 0
      visit_order = [7000]
      $scene = Scene_Map.new
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      if phase == "deny"
        need(court_action == :unwitnessed && @starter.receipt.nil? && @shown.empty? &&
          $player.party == immutable_party,"arrival without meeting created a gift")
      else
      need(pos == [7000,12,16] && idle?,"unexpected initial placement")
      walk(POSTWICK_TO_SOUTH_ROUTE_ARRIVAL,[7000,25,1])
      drive(8,[7000,25,0]); drive(8,[7011,14,25]); drive(8,[7011,14,24]); visit_order << pos[0]
      walk(ROUTE_OUT,[7011,17,1])
      drive(8,[7011,17,0]); drive(8,[7001,16,29]); drive(8,[7001,16,28]); visit_order << pos[0]
      trace("reach exterior Leon on foot and dispatch exactly his inert native action")
      walk(WEDGE_ACTOR_APPROACH,[7001,14,13])
      drive(8,nil,true)
      need(@starter.meet_native_actor && idle?,"same-session contact was not accepted")
      walk(STATION_CAP_CHECK,[7001,11,12])
      drive(8,nil,true)
      $game_player.turn_generic(8)
      need(!$game_player.check_event_trigger_there([0]) && idle?,"station accepted a service action")
      walk(WEDGE_RETURN_SOUTH,[7001,16,28])
      drive(2,[7001,16,29]); drive(2,[7011,17,0]); drive(2,[7011,17,1]); visit_order << pos[0]
      walk(ROUTE_RETURN,[7011,14,24])
      drive(2,[7011,14,25]); drive(2,[7000,25,0]); drive(2,[7000,25,1]); visit_order << pos[0]
      trace("return on foot to the existing Postwick court")
      walk(POSTWICK_COURT,[7000,27,19])
      need(@steps == 172 && @blocked == 2 && @crossings == 4 &&
           visit_order == [7000,7011,7001,7011,7000] && $player.party == immutable_party,
           "invalid native physical witness")
      if phase == "full"
        need(court_action == :party_full && @starter.receipt.nil? &&
          @shown.empty? && $player.party == immutable_party,"full party was altered")
      else
        need(court_action == :granted,"confirmed native menu did not grant")
        p = $player.party.last
        need(@shown == [["grant",:choice],["grant",:confirm]] && p.species == :SCORBUNNY &&
          p.level == 5 && p.moves.map(&:id) == [:TACKLE,:GROWL] &&
          $player.party[0,immutable_party.length] == immutable_party &&
          $player.party.length == immutable_party.length + 1 &&
          @starter.receipt == {slot:"galar.b01e.postwick.initial_partner",species: :SCORBUNNY,level:5,index:immutable_party.length},
          "wrong species/moves, party change or grant receipt")
        need(court_action == :already_granted && $player.party.length == immutable_party.length+1 &&
          $player.party.last.equal?(p),"repeated Action granted again")
        # Keep the owned render window alive until Windows witnessed the
        # physical final key's release. This never runs before grant/proof.
        ack = File.join(@profile,"physical-confirm-release.txt")
        until_seen = System.uptime + 12
        loop do
          Graphics.update
          Input.update
          break if File.file?(ack) && File.binread(ack) == "#{@token},grant,space_released" &&
                   !Input.press?(Input::USE)
          need(System.uptime < until_seen,"missing final physical key release")
        end
      end
      end
      owned_after = [:GROOKEY,:SCORBUNNY,:SOBBLE].map { |id| $player.pokedex.owned?(id) }
      expect_owned = owned_before.dup
      expect_owned[1] = true if phase == "grant"
      need(owned_after == expect_owned && Dir.empty?(saves),"non-target acquisition or save occurred")
    ensure
      initial.each { |file,bytes| File.binwrite(file,bytes) }
      File.binwrite(GRAPH,original_graph)
      MapFactoryHelper.clear
      $scene.send(:disposeSpritesets) if $scene && $scene.respond_to?(:disposeSpritesets,true)
    end
    need(initial.all? { |file,bytes| File.binread(file) == bytes } &&
         File.binread(GRAPH) == original_graph,"scratch graph or event files were not restored")
    File.binwrite(File.join(@profile,"terrain.txt"),
      [token,MARKER,phase,@steps,@crossings,@shown.length,$player.party.length,0].join(","))
  end
end
