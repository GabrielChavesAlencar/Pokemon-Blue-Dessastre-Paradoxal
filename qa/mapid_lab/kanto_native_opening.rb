# Read-only checkpoints and footpaths from the current native map.
module BlueMapIDKantoOpeningQA
  ROOT = BlueMapIDKantoStartQA::ROOT
  NONCE = BlueMapIDKantoStartQA::NONCE
  STEPS = { 2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1] }.freeze

  @seen = {}

  def self.observe(event)
    receiver = event.self
    method = event.method_id
    call = event.event == :call
    if receiver.is_a?(CharacterSelectionScene) && method == :pbMidScene && call
      mark("character", "native")
    elsif receiver.is_a?(PokemonEntryScene2) && method == :pbEntry && call
      mark("name_cursor", receiver.instance_variable_get(:@cursorpos))
    elsif defined?(PokemonEntryScene) && receiver.is_a?(PokemonEntryScene) && method == :pbEntry && call
      mark("name_keyboard", "native")
    elsif receiver.equal?(BlueKantoPilot)
      if method == :choose_profile && call
        mark("profile", position.join(","))
      elsif method == :choose_profile && !call
        mark("profile_done", position.join(","))
      elsif method == :meet_mom
        mark(call ? "mom" : "mom_done", position.join(","))
      elsif method == :choose_starter
        mark(call ? "oak" : "oak_done", position.join(","))
      elsif method == :choose_starter_ball && call
        mark("starter_ball", event.binding.local_variable_get(:species))
      elsif method == :choose_starter_ball && !call && BlueKantoPilot.starter
        pkmn = $player.party.first
        if $player.party.length == 1 && pkmn.species == :SQUIRTLE && pkmn.level == 5 &&
           !pkmn.fainted? && $player.badge_count.zero? && BlueKantoPilot.starter == :SQUIRTLE
          @starter_identity = pkmn.personalID
          mark("starter", "species=SQUIRTLE level=5 party=1 badges=0")
          mark("party_identity", @starter_identity)
        end
      elsif method == :rival
        mark("rival_start", position.join(",")) if call
        if !call && @starter_identity
          mark("rival_return", event.return_value == true ? "victory" : "battle_unfinished")
        end
      end
    end
    if !call && receiver.equal?($scene) && receiver.is_a?(Scene_Map)
      mark("oak_lab", position.join(",")) if method == :transfer_player && position == [277,6,12]
      update if method == :update
    end
    if @starter_identity
      unless @resumed
        if !call && receiver.equal?(TrainerBattle) && method == :start
          mark("rival_battle_engine", "result=#{event.return_value.inspect}, hp=#{$player.party.first.hp}")
        elsif !call && receiver.is_a?(Battle) && method == :pbEndOfBattle
          mark("rival_battle_decision", "decision=#{receiver.decision}, hp=#{$player.party.first.hp}")
        end
        battle_observation(event) unless @seen["rival_return"]
      end
      travel_observation(event)
      save_observation(event)
    end
  rescue StandardError => error
    File.binwrite(File.join(ROOT, "error.txt"), error.full_message)
    exit! 1
  end

  def self.mark(name, value)
    return if @seen[name]
    BlueMapIDKantoStartQA.record(name + ".txt", value)
    @seen[name] = true
  end

  def self.battle_observation(event)
    return unless @seen["rival_start"]
    call = event.event == :call
    if event.self.is_a?(Battle::Scene) && event.method_id == :pbCommandMenuEx && call
      @in_battle_command = true
      actor = $player.party.first
      commands = event.self.instance_variable_get(:@lastCmd)
      healing = $bag.quantity(:POTION)
      @battle_turn = (@battle_turn || 0) + 1
      mark("battle_turn_#{@battle_turn}", [actor.hp, actor.totalhp, healing, commands.first].join(","))
    elsif event.self.is_a?(Battle::Scene) && event.method_id == :pbCommandMenuEx
      @in_battle_command = false
      mark("battle_selected_#{@battle_turn}", event.return_value)
    elsif event.self.is_a?(Battle::Scene) && event.method_id == :pbFightMenu
      @in_fight_command = call
      if call
        battle = event.self.instance_variable_get(:@battle)
        moves = battle.battlers.first.moves.map(&:id)
        mark("battle_attack_#{@battle_turn}", moves.index(:TACKLE))
      end
    elsif !call && event.self.is_a?(Battle::Scene) && event.method_id == :pbUpdate
      sprites = event.self.instance_variable_get(:@sprites)
      if @in_battle_command
        window = sprites["commandWindow"]
        mark("battle_cursor_#{@battle_turn}_#{window.index}", "visible") if window.visible
      elsif @in_fight_command
        window = sprites["fightWindow"]
        mark("battle_move_#{@battle_turn}_#{window.index}", "visible") if window.visible
      end
    elsif event.self.is_a?(PokemonBag_Scene) && event.method_id == :pbChooseItem && call
      window = event.self.instance_variable_get(:@sprites)["itemlist"]
      mark("battle_item_#{@battle_turn}", window.item)
    end
  end

  def self.travel_observation(event)
    call = event.event == :call
    if @agent && @agent_commands && !call && event.method_id == :pbShowCommands &&
       event.binding.local_variable_defined?(:commands) && event.binding.local_variable_get(:commands).equal?(@agent_commands)
      AGENT_CURSOR_TRACE.disable
      mark("agent_selected_#{@agent}", event.return_value)
      @agent_commands = nil
    end
    if @agent && call && event.method_id == :pbShowCommands && event.binding.local_variable_defined?(:defaultCmd)
      labels = event.binding.local_variable_get(:commands)
      native = event.binding.local_variable_get(:defaultCmd)
      # The agent remains on the stack while pbConfirmMessage asks Yes/No.
      # Identify its destination list before observing a choice or its labels.
      agent_menu = labels.is_a?(Array) && labels.last(2) == [_INTL("Organizar PC"), _INTL("Permanecer")]
      return unless agent_menu
      if ENV["BLUE_MAPID_QA_JOHTO"] == "1"
        state = BlueRegions.snapshot
        destination = BlueRegionTravel.destination(state, "JOHTO")
        mark("agent_menu_#{@agent}", "keys=#{BlueRegions.circuit.inspect} labels=#{labels.inspect} johto_destination=#{destination.inspect}")
        johto = _INTL("{1} (viajar)", BlueRegions.info("JOHTO")["name"])
        if %w[KANTO DECADES].include?(@agent)
          unless labels.include?(johto)
            reason = nil
            points = BlueRegionTravel.lab_johto_points { |detail| reason = detail }
            raise "Johto unavailable in the native #{@agent} NPC menu: points=#{points.inspect} reason=#{reason.inspect}"
          end
          mark("johto_available_#{@agent}", "native_menu")
        end
        route = {"KANTO"=>"JOHTO", "JOHTO"=>"DECADES", "DECADES"=>"KANTO"}
        if ENV["BLUE_MAPID_QA_HOENN"] == "1"
          route["JOHTO"] = "HOENN"
          route["HOENN"] = "DECADES"
          if @agent == "JOHTO"
            label = _INTL("{1} (viajar)", BlueRegions.info("HOENN")["name"])
            points = BlueRegionTravel.lab_hoenn_points
            raise "Littleroot unavailable: points=#{points.inspect} labels=#{labels.inspect}" unless
              points && labels.include?(label)
            mark("hoenn_available_JOHTO", "native_menu")
          end
        end
        if ENV["BLUE_MAPID_QA_SINNOH"] == "1"
          route["HOENN"] = "SINNOH"
          route["SINNOH"] = "DECADES"
          if @agent == "HOENN"
            label = _INTL("{1} (viajar)", BlueRegions.info("SINNOH")["name"])
            points = BlueRegionTravel.sinnoh_points
            raise "Twinleaf unavailable: points=#{points.inspect} labels=#{labels.inspect}" unless
              points && labels.include?(label)
          end
        end
        if ENV["BLUE_MAPID_QA_UNOVA"] == "1"
          route["SINNOH"] = "UNOVA"
          route["UNOVA"] = "DECADES"
          if @agent == "SINNOH"
            label = _INTL("{1} (viajar)", BlueRegions.info("UNOVA")["name"])
            points = BlueRegionTravel.unova_points
            raise "Nuvema unavailable: points=#{points.inspect} labels=#{labels.inspect}" unless
              points && labels.include?(label)
          end
        end
        if ENV["BLUE_MAPID_QA_KALOS"] == "1"
          route["UNOVA"] = "KALOS"
          route["KALOS"] = "DECADES"
          if @agent == "UNOVA"
            label = _INTL("{1} (viajar)", BlueRegions.info("KALOS")["name"])
            points = BlueRegionTravel.kalos_points
            raise "Vaniville unavailable: points=#{points.inspect} labels=#{labels.inspect}" unless
              points && labels.include?(label)
          end
        end
        name = route.fetch(@agent)
      else
        name = @agent == "KANTO" ? "DECADES" : "KANTO"
      end
      expected = _INTL("{1} (viajar)", BlueRegions.info(name)["name"])
      index = labels.index(expected)
      if index && native == 0
        if ENV["BLUE_MAPID_QA_KALOS"] == "1"
          @agent_commands = labels
          AGENT_CURSOR_TRACE.enable
        end
        mark("agent_choice_#{@agent}", index)
      end
    end
    return unless event.self.equal?(BlueRegionTravel)
    region = BlueRegions.snapshot["current"]
    if call && event.method_id == :agent
      from_npc = event.binding.local_variable_get(:from_npc)
      id = pbMapInterpreter.instance_variable_get(:@event_id)
      npc = $game_map.events[id]
      raise "travel did not start from a physical regional event" unless from_npc && regional_agent?(npc)
      mark("agent_#{region}", [*position, npc.id, npc.x, npc.y].join(","))
      @agent = region
    elsif !call && event.method_id == :agent
      AGENT_CURSOR_TRACE.disable if AGENT_CURSOR_TRACE.enabled?
      @agent_commands = nil
      @agent = nil
    elsif call && event.method_id == :travel
      key = event.binding.local_variable_get(:key)
      mark("travel_#{key}", region)
    elsif !call && event.method_id == :travel && event.return_value == true
      map = region == "DECADES" ? Integer(ENV.fetch("BLUE_MAPID_QA_CHERRYHILL", "77")) : 276
      state = BlueRegions.snapshot
      if region == "JOHTO" && ENV["BLUE_MAPID_QA_JOHTO"] == "1"
        arrival, npc = BlueRegionTravel.lab_johto_points
        map = arrival[0]
        invalid = BlueRegionTravel.lab_johto_walkable?($game_map,-1,-1,2)
        raise "invalid native New Bark arrival" unless position == arrival.first(3) &&
          $game_player.direction == arrival[3] && !invalid && state["leagues"].empty? &&
          $game_map.events.values.any? { |event| regional_agent?(event) && [event.x,event.y] == npc[1,2] }
        mark("johto_arrival", "#{arrival.join(',')} npc=#{npc.join(',')} invalid_point_refused=1")
      end
      if region == "HOENN" && ENV["BLUE_MAPID_QA_HOENN"] == "1"
        arrival, npc = BlueRegionTravel.lab_hoenn_points
        map = 2000
        raise "invalid native Littleroot arrival" unless arrival.first == map &&
          position == arrival.first(3) && $game_player.direction == arrival[3] &&
          state["leagues"].empty? &&
          $game_map.events.values.any? { |event| regional_agent?(event) && [event.x,event.y] == npc[1,2] } &&
          !BlueRegionTravel.lab_johto_walkable?($game_map,-1,-1,2)
        mark("hoenn_arrival", "#{arrival.join(',')} npc=#{npc.join(',')} invalid_point_refused=1")
      end
      if region == "SINNOH" && ENV["BLUE_MAPID_QA_SINNOH"] == "1"
        arrival, npc = BlueRegionTravel.sinnoh_points
        map = 3002
        raise "invalid native Twinleaf arrival" unless arrival.first == map &&
          position == arrival.first(3) && $game_player.direction == arrival[3] &&
          state["leagues"].empty? &&
          $game_map.events.values.any? { |event| regional_agent?(event) && [event.x,event.y] == npc[1,2] } &&
          !BlueRegionTravel.lab_johto_walkable?($game_map,-1,-1,2)
        mark("sinnoh_arrival", "#{arrival.join(',')} npc=#{npc.join(',')} invalid_point_refused=1")
      end
      if region == "UNOVA" && ENV["BLUE_MAPID_QA_UNOVA"] == "1"
        arrival, npc = BlueRegionTravel.unova_points
        map = 4002
        raise "invalid native Nuvema arrival" unless arrival.first == map &&
          position == arrival.first(3) && $game_player.direction == arrival[3] &&
          state["leagues"].empty? && GameData::MapMetadata::DATA.fetch(map).outdoor_map &&
          $game_map.events.values.any? { |event| regional_agent?(event) && [event.x,event.y] == npc[1,2] } &&
          !BlueRegionTravel.lab_johto_walkable?($game_map,-1,-1,2)
        mark("unova_arrival", "#{arrival.join(',')} npc=#{npc.join(',')} invalid_point_refused=1")
      end
      if region == "KALOS" && ENV["BLUE_MAPID_QA_KALOS"] == "1"
        arrival, npc = BlueRegionTravel.kalos_points
        map = 5002
        raise "invalid native Vaniville arrival" unless arrival.first == map &&
          position == arrival.first(3) && $game_player.direction == arrival[3] &&
          state["leagues"].empty? &&
          $game_map.events.values.any? { |event| regional_agent?(event) && [event.x,event.y] == npc[1,2] } &&
          !BlueRegionTravel.lab_johto_walkable?($game_map,-1,-1,2)
        mark("kalos_arrival", "#{arrival.join(',')} npc=#{npc.join(',')} invalid_point_refused=1")
      end
      raise "unexpected regional arrival: #{position.inspect}" unless position.first == map &&
        state["initial"] == "KANTO" && (region != "KANTO" || position == [276,18,8]) &&
        $player.party.length == 1 && $player.party.first.personalID == @starter_identity &&
        !$player.party.first.fainted? && $player.badge_count.zero?
      mark("arrived_#{region}", [*position, "party_preserved=1", "badges=0"].join(","))
    end
  end

  def self.regional_agent?(npc)
    npc && npc.trigger == 0 && Array(npc.list).any? do |command|
      command.code == 355 && command.parameters[0].to_s == "BlueRegionTravel.agent(true)"
    end
  end

  def self.save_observation(event)
    receiver = event.self
    method = event.method_id
    call = event.event == :call
    if defined?(VoltseonsPauseMenu) && receiver.is_a?(VoltseonsPauseMenu) && method == :update && !call
      mark("pause_open", "native")
      selection = receiver.instance_variable_get(:@current_selection)
      if @last_selection != selection
        @last_selection = selection
        index = @pause_count ||= 0
        unless @save_handler
          MenuHandlers.each(:pause_menu) do |key, entry|
            @save_handler = entry.fetch("effect") if key == :save
          end
        end
        entry = receiver.instance_variable_get(:@entries).fetch(selection)
        mark("pause_#{index}", entry.fetch(:proc).equal?(@save_handler) ? "Save" : "other")
        @pause_count += 1
      end
    elsif receiver.is_a?(PokemonSaveScreen) && method == :pbSaveScreen &&
          ENV["BLUE_MAPID_QA_MIDPOINT_CONTINUE"] == "1"
      if call
        mark("save_screen_entry", [event.path, event.lineno, $player.save_slot].inspect)
        source = event.path
        raise "unexpected native save screen location" unless source.include?("Auto Multi Save") ||
          source.include?("[Infinite Save Backups] Infinite Save Backups.rb")
        raise "unexpected slot entering native Pallet save" unless
          $player.save_slot == "File A" && position == [276,18,8]
        @native_save_screen = receiver
        @native_save_depth = (@native_save_depth || 0) + 1
        mark("save_screen", "File A")
      elsif @native_save_screen.equal?(receiver)
        @native_save_depth -= 1
        if @native_save_depth.zero?
          mark("save_screen_result", event.return_value.inspect)
          @native_save_screen = nil
        end
      end
    elsif receiver.is_a?(PokemonSaveScreen) && method == :slotSelectCommands && call
      binding = event.binding
      mark("save_slot", binding.local_variable_get(:choices)[binding.local_variable_get(:defaultCmd)])
    elsif call && @native_save_screen && receiver.equal?(@native_save_screen) &&
          [:pbMessage,:pbShowCommands].include?(method)
      observe_save_dialog(event)
    elsif receiver.equal?(Game) && method == :save && !call && event.return_value &&
          event.binding.local_variable_defined?(:slot) && event.binding.local_variable_get(:slot) == "File A" &&
          @seen[save_arrival]
      if ENV["BLUE_MAPID_QA_MIDPOINT_CONTINUE"] == "1"
        raise "unverified native Pallet save" unless @seen["save_screen"] &&
          (@seen["save_slot"] || @seen["save_active_slot"] || @seen["save_message_slot"]) &&
          $player.save_slot == "File A" && position == [276,18,8] &&
          $player.party.length == 1 && $player.party.first.personalID == @starter_identity
      end
      mark("saved", "File A")
    end
  end

  def self.observe_save_dialog(event)
    frame = event.binding
    fields = [:commands, :choices, :message, :defaultCmd, :default_cmd, :args].to_h do |key|
      [key, frame.local_variable_defined?(key) ? frame.local_variable_get(key) : nil]
    end
    labels = fields[:commands] || fields[:choices] ||
             (fields[:args].is_a?(Array) && fields[:args].first)
    return unless labels.is_a?(Array)
    @save_dialogs ||= 0
    if @save_dialogs < 8
      mark("save_dialog_#{@save_dialogs}", [event.method_id, event.path, fields[:message],
                                          labels, fields[:defaultCmd], fields[:default_cmd]].inspect)
      @save_dialogs += 1
    end
    translate = ->(label) { BlueLocale.translate(label) }
    shown = labels.map(&translate)
    file_a = ["Save to File A", "Save to another file", "Cancel"].map(&translate)
    file_a_with_backups = ["Save to File A", "Save to another file", "Name the next backup",
                           "Open the screenshot folder", "Cancel"].map(&translate)
    yes_no = ["Yes", "No"].map(&translate)
    index = fields[:defaultCmd] || fields[:default_cmd]
    if shown == file_a || shown == file_a_with_backups
      raise "native active save is not File A" unless $player.save_slot == "File A"
      if event.method_id == :pbShowCommands
        index ||= fields[:args][1] if fields[:args].is_a?(Array)
        mark("save_active_slot", "File A,#{index}") if [0,1,2].include?(index)
      elsif fields[:message] && translate.call(fields[:message]) == translate.call("Would you like to save the game?")
        # Auto Multi Save supplies only the third (cancel) argument to
        # pbMessage; its active slot is the first option, with cursor zero.
        mark("save_message_slot", "File A,#{index || 0}")
      end
    elsif @seen["save_slot"] && shown == yes_no && [0,1].include?(index) &&
          event.method_id == :pbShowCommands
      @save_confirmations ||= 0
      mark("save_confirmation_#{@save_confirmations}", index)
      @save_confirmations += 1
    end
  end

  def self.position
    [$game_map.map_id, $game_player.x, $game_player.y]
  end

  def self.save_arrival
    return "arrived_KALOS" if ENV["BLUE_MAPID_QA_KALOS"] == "1" &&
                              ENV["BLUE_MAPID_KANTO_CONTINUE"] != "1"
    return "arrived_UNOVA" if ENV["BLUE_MAPID_QA_UNOVA"] == "1" &&
                              ENV["BLUE_MAPID_KANTO_CONTINUE"] != "1"
    return "arrived_SINNOH" if ENV["BLUE_MAPID_QA_SINNOH"] == "1" &&
                               ENV["BLUE_MAPID_KANTO_CONTINUE"] != "1"
    "arrived_KANTO"
  end

  def self.resume_midpoint
    @resumed = true
    @starter_identity = Integer(ENV.fetch("BLUE_MAPID_KANTO_PARTY_ID"))
    TRACE.enable
  end

  def self.update
    return if $game_player.moving?
    point = position
    mark("downstairs", point.join(",")) if point == [278, 9, 2]
    mark("pallet", point.join(",")) if point == [276, 18, 8]
    mark("oak_lab", point.join(",")) if point == [277, 6, 12]
    mark("pallet_return", point.join(",")) if point == [276,28,14] && @starter_identity
    if @seen[save_arrival] && !pbMapInterpreterRunning? && !$game_temp.message_window_showing
      mark("round_trip_field", point.join(","))
    end
    @serial ||= 1
    path = File.join(ROOT, "request-#{@serial}.txt")
    return unless File.file?(path)
    nonce, map, event, action = File.binread(path).strip.split("|", 4)
    raise "invalid QA route request" unless nonce == NONCE && %w[touch use].include?(action)
    if Integer(map) == point.first
      if event == "agent"
        targets = $game_map.events.values.select { |npc| regional_agent?(npc) }
        target = targets.min_by { |npc| (npc.x - point[1]).abs + (npc.y - point[2]).abs }
      else
        target = $game_map.events.fetch(Integer(event))
      end
    end
    steps, final = route(target, action) if target
    info = target && [target.id, target.name.gsub(/[|\r\n]/, " "), target.x, target.y, target.trigger]
    result = [NONCE, *point, $game_player.direction, Array(info).join(","), Array(steps).join(","), final]
    tmp = File.join(ROOT, "response-#{@serial}.tmp")
    File.binwrite(tmp, result.join("|"))
    File.rename(tmp, File.join(ROOT, "response-#{@serial}.txt"))
    @serial += 1
  end

  def self.route(target, action)
    from = [$game_player.x, $game_player.y]
    tile = [target.x, target.y]
    # Exclude unrelated touch events. The final step to the chosen door is
    # issued as real input even when the door itself blocks physical movement.
    touch = $game_map.events.values.select { |event| [1, 2].include?(event.trigger) }
    forbidden = touch.to_h { |event| [[event.x, event.y], true] }
    forbidden[tile] = true
    queue = [[from, []]]
    seen = { from => true }
    until queue.empty?
      cell, path = queue.shift
      STEPS.each do |direction, (dx, dy)|
        next_cell = [cell[0] + dx, cell[1] + dy]
        if next_cell == tile
          # Action NPCs are approached from below so facing them never
          # requires a passable side step onto an occupied event tile.
          final = $game_player.passable?(cell[0], cell[1], direction)
          return [path, direction] if action == "touch" || !final
        end
        next if forbidden[next_cell] || seen[next_cell] || !$game_map.valid?(*next_cell)
        next unless $game_player.passable?(cell[0], cell[1], direction)
        seen[next_cell] = true
        queue << [next_cell, path + [direction]]
      end
    end
    nil
  end

  # Witness the actual local window of the NPC's command loop. A class
  # update can be inherited or replaced by a plugin, so do not depend on it.
  def self.observe_agent_cursor(event)
    return unless @agent && @agent_commands && event.method_id == :pbShowCommands
    frame = event.binding
    return unless frame.local_variable_defined?(:commands) &&
                  frame.local_variable_get(:commands).equal?(@agent_commands)
    window = if frame.local_variable_defined?(:cmdwindow)
               frame.local_variable_get(:cmdwindow)
             else
               frame.local_variables.select { |name| name.to_s.match?(/win/i) }
                    .map { |name| frame.local_variable_get(name) }
                    .find { |candidate| candidate.respond_to?(:commands) && candidate.commands == @agent_commands }
             end
    if window && window.respond_to?(:visible) && window.visible && window.respond_to?(:index) &&
       window.index.is_a?(Integer) && window.index.between?(0, @agent_commands.length - 1)
      mark("agent_cursor_#{@agent}_#{window.index}", "visible")
    end
  end

  AGENT_CURSOR_TRACE = TracePoint.new(:line) { |event| observe_agent_cursor(event) }
  TRACE = TracePoint.new(:call, :return) { |event| observe(event) }
end
