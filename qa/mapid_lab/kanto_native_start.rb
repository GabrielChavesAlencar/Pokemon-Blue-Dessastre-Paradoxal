# Read-only observer for the installed runtime's native title and first field.
module BlueMapIDKantoStartQA
  def self.need(ok, why)
    raise why unless ok
  end

  ROOT = File.realpath(ENV.fetch("BLUE_MAPID_KANTO_START_PROOF"))
  NONCE = ENV.fetch("BLUE_MAPID_KANTO_START_NONCE")
  def self.record(file, value)
    file = "decades_" + file if ENV["BLUE_MAPID_QA_DECADES"] == "1"
    File.open(File.join(ROOT, file), "wbx") { |stream| stream.write("#{NONCE},#{value}\n") }
  end

  def self.observe_continue(event)
    method = event.method_id
    receiver = event.self
    if event.event == :call && method == :pbChoose && receiver.is_a?(PokemonLoad_Scene) && !@continue_menu
      commands = receiver.instance_variable_get(:@blue_kanto_commands)
      order = receiver.instance_variable_get(:@blue_kanto_order)
      index = event.binding.local_variable_get(:continue_idx)
      need(commands.first.include?("File A") && order.first == index && index >= 0,
           "native continuation did not select File A")
      @continue_menu = true
      record("continue_title.txt", "File A")
    elsif event.event == :return && method == :load && receiver.equal?(Game)
      need(@continue_menu, "Game.load before the native Continue menu")
      @continued = true
    elsif event.event == :call && method == :main && @continued && receiver.is_a?(Scene_Map)
      TRACE.disable
      state = BlueRegions.snapshot
      position = [$game_map.map_id, $game_player.x, $game_player.y]
      midpoint = ENV["BLUE_MAPID_QA_MIDPOINT_CONTINUE"] == "1"
      unova = ENV["BLUE_MAPID_QA_UNOVA"] == "1"
      kalos = ENV["BLUE_MAPID_QA_KALOS"] == "1"
      region = kalos ? "KALOS" : (unova ? "UNOVA" : "SINNOH")
      mid = kalos ? 5002 : (unova ? 4002 : 3002)
      if midpoint
        points = case region
                 when "KALOS" then BlueRegionTravel.kalos_points
                 when "UNOVA" then BlueRegionTravel.unova_points
                 else BlueRegionTravel.sinnoh_points
                 end
      end
      expected = midpoint ? points&.first&.first(3) : [276,18,8]
      need(expected && position == expected && state["initial"] == "KANTO" &&
           state["current"] == (midpoint ? region : "KANTO") &&
           $player.save_slot == "File A" && $player.badge_count.zero? && $player.party.length == 1 &&
           $player.party.first.species == :SQUIRTLE &&
           $player.party.first.personalID.to_s == ENV.fetch("BLUE_MAPID_KANTO_PARTY_ID"),
           "native Continue differs from the saved region, party, slot or map")
      if ENV["BLUE_MAPID_QA_SINNOH"] == "1"
        history = [["KANTO","JOHTO",276,1002], ["JOHTO","HOENN",1002,2000],
                   ["HOENN","SINNOH",2000,3002]]
        history << ["SINNOH","UNOVA",3002,4002] if unova
        history << ["UNOVA","KALOS",4002,5002] if kalos
        history += [[region,"DECADES",mid,9077], ["DECADES","KANTO",9077,276]] unless midpoint
        need(state.fetch("travel_history").last(history.length) == history &&
             state["leagues"].empty?, "Continue did not preserve the physical Sinnoh route")
        if midpoint
          record("midpoint_continued.txt", "File A,#{expected[0]},0,SQUIRTLE")
          BlueMapIDKantoOpeningQA.resume_midpoint
          return
        end
        path = [history.first[2], *history.map { |leg| leg[3] }].join(",")
        record("regional_history.txt", path)
      elsif ENV["BLUE_MAPID_QA_HOENN"] == "1"
        history = state.fetch("travel_history")
        need(history.last(4) == [["KANTO","JOHTO",276,1002],["JOHTO","HOENN",1002,2000],
                                 ["HOENN","DECADES",2000,9077],["DECADES","KANTO",9077,276]] &&
             state["leagues"].empty?, "Continue did not preserve the physical Hoenn route")
        record("hoenn_history.txt", "276,1002,2000,9077,276")
      end
      record("continued.txt", "File A,276,18,8,0,SQUIRTLE")
      exit
    end
  end

  def self.observe(t)
    return observe_continue(t) if ENV["BLUE_MAPID_KANTO_CONTINUE"] == "1"
    if t.event == :call && t.method_id == :pbChoose && t.self.is_a?(PokemonLoad_Scene)
      return if @menu
      need(t.self.method(:pbChoose).owner == BlueKantoTitle::Scene, "expected installed Kanto title")
      commands = t.self.instance_variable_get(:@blue_kanto_commands)
      need(commands && commands.first == _INTL("New Game"), "clean title did not put New Game first")
      @menu = true
      record("title.txt", "native-new-game-menu")
    elsif t.self.equal?(BlueKantoTitle) && t.method_id == :choose_start_region
      if t.event == :call
        @choosing = true
      else
        @choosing = false
        expected = ENV["BLUE_MAPID_QA_DECADES"] == "1" ? :decades : :integrated
        need(@region_menu && t.return_value == expected, "native title chose the wrong region")
        @selected = true
        record("selection.txt", "integrated-region")
      end
    elsif t.event == :call && t.method_id == :pbShowCommands && @choosing
      # Locale wraps this call before the native window receives the default index.
      return if @region_menu || !t.binding.local_variable_defined?(:defaultCmd)
      commands = t.binding.local_variable_get(:commands)
      initial = t.binding.local_variable_get(:defaultCmd)
      need(commands[0] == _INTL("Decades") && commands[1] == _INTL("Kanto") && initial == 0,
           "unexpected native region menu: #{commands.first(2).inspect}, default=#{initial.inspect}")
      @region_menu = true
      record("region_menu.txt", "decades-0,kanto-1")
    elsif t.event == :return && t.method_id == :start_new && t.self.equal?(Game)
      need(@selected, "native Game.start_new bypassed the title selector")
      @started = true
    elsif t.event == :call && t.method_id == :main && @started && t.self.is_a?(Scene_Map)
      TRACE.disable
      pos = [$game_map.map_id, $game_player.x, $game_player.y]
      state = BlueRegions.snapshot
      if ENV["BLUE_MAPID_QA_DECADES"] == "1"
        need(pos == [9001,9,7] && state.values_at("initial", "current") == ["DECADES", "DECADES"] &&
             $data_system.instance_variable_get(:@edit_map_id) == 9033 && $player.badge_count.zero? &&
             SaveData.get_newest_save_slot.nil?, "native Decades start or System editor point differs")
        need(BlueRegionTravel.decades_city_map_id == 9077, "wrong projected Cherryhill identity")
        airport = load_data("Data/Map9032.rxdata").events.fetch(3)
        need(airport.pages.flat_map(&:list).any? { |command|
          command.code == 201 && command.parameters == [0,9077,19,17,2,1]
        }, "Airport event 3 lost its separate native destination")
        record("success.txt", "9001,9,7,airport=9032:3>9077:19:17")
        exit
      end
      need(pos == [278,25,7] && BlueRegionStart.kanto_spawn == pos &&
           state["initial"] == "KANTO" && state["current"] == "KANTO",
           "native initial field differs: #{pos.inspect}, #{state.values_at('initial','current').inspect}")
      need($player.badge_count.zero?, "new save has badges")
      need(BlueKantoPilot.kanto_map_id(5) == 276 && BlueRegionTravel.kanto_town_point == [276,18,8,2],
           "Pallet source 005 or native arrival does not match the projection")
      need(SaveData.get_newest_save_slot.nil?, "opening proof unexpectedly created a slot")
      record("success.txt", "MAPID_QA_KANTO_NATIVE_NEW_GAME_OK,278,25,7,0,276")
      BlueMapIDKantoOpeningQA::TRACE.enable
    end
  rescue StandardError => error
    File.binwrite(File.join(ROOT, "error.txt"), error.full_message)
    exit! 1
  end

  def self.install
    need(NONCE.match?(/\A[0-9a-f]{32}\z/) && File.basename(ROOT) == "blue-mapid-kanto-start",
         "invalid native proof root")
    expected = File.realpath(ENV.fetch("BLUE_MAPID_KANTO_START_SAVE"))
    need(File.realpath(System.data_directory).casecmp?(expected) &&
         File.realpath(SaveData::SAVE_DIR).casecmp?(expected) &&
         SaveData.get_newest_save_slot == (ENV["BLUE_MAPID_KANTO_CONTINUE"] == "1" ? "File A" : nil),
         "native startup is not using the new disposable profile")
    TRACE.enable
  end

  TRACE = TracePoint.new(:call, :return) { |event| observe(event) }
end
