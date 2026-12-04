# Read-only title/field observers. Native menus, movement and save run normally.
module BlueMapIDFiveStartQA
  REGIONS = {
    "JOHTO"=>[[1002,13,35],[:CHIKORITA,:CYNDAQUIL,:TOTODILE]],
    "HOENN"=>[[2000,10,10],[:TREECKO,:TORCHIC,:MUDKIP]],
    "SINNOH"=>[[3002,18,18],[:TURTWIG,:CHIMCHAR,:PIPLUP]],
  }.freeze
  TITLE_ORDER = ["Decades","Kanto","Johto","Hoenn","Sinnoh"].freeze
  MENU_INDEX = {"JOHTO"=>2,"HOENN"=>3,"SINNOH"=>4}.freeze
  ROOT = File.realpath(ENV.fetch("BLUE_MAPID_FIVE_PROOF"))
  NONCE = ENV.fetch("BLUE_MAPID_FIVE_NONCE")
  REGION = ENV.fetch("BLUE_MAPID_FIVE_REGION")
  MODE = ENV.fetch("BLUE_MAPID_FIVE_MODE")
  POSITION, SPECIES = REGIONS.fetch(REGION)
  @once = {}

  def self.need(ok, why)
    raise why unless ok
  end

  def self.mark(key, value)
    return if @once[key]
    @once[key] = true
    path = File.join(ROOT,key+".txt")
    tmp = path+".tmp"
    File.open(tmp,"wbx") { |io| io.write("#{NONCE},#{value}\n") }
    File.rename(tmp,path)
  end

  def self.pos
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.check_field
    state = BlueRegions.snapshot
    party = $player.party
    p = party.first
    need(pos == POSITION && state.values_at("initial","current") == [REGION,REGION] &&
         BlueRegions.active? && state.fetch("travel_history", []).empty? && state.fetch("leagues").empty? && $player.badge_count.zero? &&
         party.length == 1 && p.species == SPECIES.first && p.level == 5 && !p.fainted?,
         "direct-start or Continue differs: #{pos.inspect} #{state.values_at('initial','current').inspect} #{party.map(&:species).inspect}")
    p.personalID.to_s
  end

  def self.observe_title(t)
    call = t.event == :call
    r,m,b = t.self,t.method_id,t.binding
    if call && m == :pbChoose && r.is_a?(PokemonLoad_Scene) && !@title
      need(r.method(:pbChoose).owner == BlueKantoTitle::Scene,"expected installed native title selector")
      cmds = r.instance_variable_get(:@blue_kanto_commands)
      if MODE == "continue"
        order = r.instance_variable_get(:@blue_kanto_order)
        index = b.local_variable_get(:continue_idx)
        need(cmds.first.include?("File A") && order.first == index && index >= 0,
             "original installed Continue did not offer File A first")
        mark("title","File A")
      else
        need(cmds.first == _INTL("New Game"),"clean profile did not show real New Game first")
        mark("title","New Game")
      end
      @title = true
    elsif MODE == "continue"
      if !call && r.equal?(Game) && m == :load
        need(@title,"continued before actual native title menu")
        @started = true
      elsif call && r.equal?(BlueKantoTitle) && m == :choose_start_region
        raise "Continue entered the regional New Game picker"
      end
    elsif r.equal?(BlueKantoTitle) && m == :choose_start_region
      if call
        need(@title,"region menu before native title")
        @region_scope = true
      else
        @region_scope = false
        need(@region_menu && @starter_choice && t.return_value == :integrated,"native title did not accept the regional choice")
        @selected = true
      end
    elsif defined?(BlueMapIDLabRegionalStart) && r.equal?(BlueMapIDLabRegionalStart) && m == :request_initial
      if call
        need(@region_scope && @region_confirmed,"regional provider was called without a matching title choice")
        @starter_scope = true
      else
        need(@starter_choice && t.return_value == true,"starter provider refused active regional start")
        @starter_scope = false
      end
    elsif m == :pbShowCommands && b.local_variable_defined?(:commands) && b.local_variable_defined?(:defaultCmd)
      commands = b.local_variable_get(:commands)
      first = b.local_variable_get(:defaultCmd)
      if @starter_scope && commands == SPECIES.map { |id| GameData::Species.get(id).name } + [_INTL("Voltar")]
        if call && !@starter_menu
          need(first == 0,"unexpected starter cursor")
          @starter_menu = commands
          mark("starter_menu",SPECIES.join(",")+",default=0")
        elsif !call && commands.equal?(@starter_menu)
          need(t.return_value == 0,"native starter cursor selected the wrong slot #{t.return_value}")
          @starter_choice = true
        end
      elsif @region_scope && !@starter_scope
        if call && !@region_menu
          unless first == 0 && commands.first(5) == TITLE_ORDER.map { |label| _INTL(label) }
            diag = if defined?(BlueMapIDLabRegionalStart)
              gate = BlueMapIDLabRegionalStart
              %w[JOHTO HOENN SINNOH].map { |r| [r, gate.title_point(r), !!gate.roster(r),
                gate.instance_variable_get(:@lab_enabled)] }
            else
              "runtime adapter missing"
            end
            need(false, "native title order/availability differs: #{commands.inspect}; readiness=#{diag.inspect}")
          end
          @region_menu = commands
          mark("region_menu","Decades,Kanto,Johto,Hoenn,Sinnoh,default=0")
        elsif !call && commands.equal?(@region_menu)
          need(t.return_value == MENU_INDEX.fetch(REGION),"wrong native region choice #{t.return_value}")
          @region_confirmed = true
        end
      end
    elsif !call && r.equal?(Game) && m == :start_new
      need(@selected,"Game.start_new bypassed the region/starter menus")
      @started = true
    end
  end

  def self.observe_agent(t)
    call = t.event == :call
    if t.self.equal?(BlueRegionTravel) && t.method_id == :agent
      if call
        return unless t.binding.local_variable_get(:from_npc) == true
        need(check_field == @expected_id && @once["field_ready"], "departure not from the exact fresh field")
        @agent_scope = true
      elsif @agent_scope
        @agent_scope = false
        need(@agent_stay_selected && check_field == @expected_id,
             "Permanecer did not leave the fresh adventure unchanged")
        @agent_closed = true
      end
    elsif @agent_scope && t.method_id == :pbShowCommands && !call && @agent_commands &&
          t.binding.local_variable_defined?(:commands) &&
          t.binding.local_variable_get(:commands).equal?(@agent_commands) &&
          t.return_value == @agent_stay_index
      @agent_stay_selected = true
      AGENT_CURSOR_TRACE.disable
    elsif @agent_scope && call && t.method_id == :pbShowCommands && !@once["agent_menu"] &&
          t.binding.local_variable_defined?(:commands)
      commands = t.binding.local_variable_get(:commands)
      return unless commands.is_a?(Array) && commands.include?(_INTL("Permanecer"))
      %w[DECADES KANTO].each do |key|
        label = _INTL("{1} (viajar)", BlueRegions.info(key).fetch("name"))
        need(commands.include?(label), "missing available departure #{key}")
      end
      @agent_commands = commands
      @agent_stay_index = commands.index(_INTL("Permanecer"))
      need(@agent_stay_index == commands.length - 1, "Permanecer was not last")
      mark("agent_menu","DECADES,KANTO,#{@agent_stay_index}")
      AGENT_CURSOR_TRACE.enable
    end
  end

  def self.observe_agent_cursor(t)
    return unless @agent_scope && t.method_id == :pbShowCommands
    b = t.binding
    return unless b.local_variable_defined?(:commands) && b.local_variable_get(:commands).equal?(@agent_commands)
    window = if b.local_variable_defined?(:cmdwindow)
               b.local_variable_get(:cmdwindow)
             else
               b.local_variables.select { |name| name.to_s.match?(/win/i) }
                 .map { |name| b.local_variable_get(name) }
                 .find { |w| w.respond_to?(:commands) && w.commands == @agent_commands }
             end
    if window && window.respond_to?(:visible) && window.visible && window.respond_to?(:index) &&
       window.index.is_a?(Integer) && window.index.between?(0, @agent_stay_index)
      mark("agent_cursor_#{window.index}","visible")
    end
  end

  AGENT_CURSOR_TRACE = TracePoint.new(:line) { |t| observe_agent_cursor(t) }

  def self.observe_field(t)
    need(@started,"field without title/Continue")
    if MODE == "continue"
      id = check_field
      need($player.save_slot == "File A" && id == ENV.fetch("BLUE_MAPID_FIVE_PARTY_ID"),
           "cold continuation lost the save slot or initial partner identity")
      mark("continued",["File A",REGION,*POSITION,SPECIES.first,5,id].join(","))
      @continued = true
      return
    end
    need(BlueRegionStart.kanto_spawn == [278,25,7] && BlueRegionTravel.kanto_town_point == [276,18,8,2] &&
         BlueRegionTravel.decades_city_map_id == 9077, "legacy Kanto or Decades projection drifted")
    airport = load_data("Data/Map9032.rxdata").events.fetch(3)
    need(airport.pages.flat_map(&:list).any? { |command|
      command.code == 201 && command.parameters == [0,9077,19,17,2,1]
    }, "legacy Decades airport destination differs")
    metadata = GameData::MapMetadata::DATA[POSITION[0]]
    points_method = {"JOHTO"=>:lab_johto_points,"HOENN"=>:lab_hoenn_points,
                     "SINNOH"=>:sinnoh_points}.fetch(REGION)
    expected_pair = [[*POSITION,2],[POSITION[0],POSITION[1],POSITION[2]+1,8]]
    need($game_player.direction == 2 && SaveData.get_newest_save_slot.nil? &&
         (!metadata || metadata.outdoor_map == true) &&
         BlueRegionTravel.public_send(points_method) == expected_pair,
         "initial position is not the audited dry outdoor start with its agent")
    @expected_id = check_field
    mark("initial",[REGION,*POSITION,SPECIES.first,5,@expected_id].join(","))
  end

  def self.field_update
    return if $game_player.moving? || $game_player.jumping? || pbMapInterpreterRunning? ||
              $game_temp.message_window_showing
    if @continued
      ack = File.join(ROOT,"continue-release.txt")
      if File.file?(ack) && File.binread(ack) == "#{NONCE},release" && !Input.press?(Input::USE)
        TRACE.disable
        exit
      end
      return
    end
    return unless MODE == "new"
    mark("field_ready",POSITION.join(","))
    mark("round_trip_field",POSITION.join(",")) if @agent_closed && pos == POSITION
  end

  def self.observe_save(t)
    r,m,b = t.self,t.method_id,t.binding
    call = t.event == :call
    if defined?(VoltseonsPauseMenu) && r.is_a?(VoltseonsPauseMenu) && m == :update && !call
      mark("pause_open","native")
      selected = r.instance_variable_get(:@current_selection)
      if @last_selection != selected
        @last_selection = selected
        unless @save_handler
          MenuHandlers.each(:pause_menu) { |key,entry| @save_handler = entry.fetch("effect") if key == :save }
        end
        entry = r.instance_variable_get(:@entries).fetch(selected)
        @pause_count ||= 0
        mark("pause_#{@pause_count}",entry.fetch(:proc).equal?(@save_handler) ? "Save" : "other")
        @pause_count += 1
      end
    elsif r.is_a?(PokemonSaveScreen) && m == :slotSelectCommands && call
      label = b.local_variable_get(:choices).fetch(b.local_variable_get(:defaultCmd))
      need(label == "File A","native save did not begin at File A")
      mark("save_slot",label)
    elsif !call && r.equal?(Game) && m == :save && t.return_value == true &&
          b.local_variable_defined?(:slot) && b.local_variable_get(:slot) == "File A"
      need(@once["save_slot"] && check_field == @expected_id,"native File A save lacks correct physical return")
      mark("saved","File A")
    end
  end

  def self.observe(t)
    unless @field
      if t.event == :call && t.method_id == :main && t.self.is_a?(Scene_Map)
        observe_field(t)
        @field = true
      else
        observe_title(t)
      end
      return
    end
    if t.event == :return && t.method_id == :update && t.self.equal?($scene) && t.self.is_a?(Scene_Map)
      field_update
    end
    observe_agent(t) if MODE == "new" && !@agent_closed
    observe_save(t) if MODE == "new" && @once["round_trip_field"] && !@once["saved"]
  rescue StandardError => error
    File.binwrite(File.join(ROOT,"error.txt"),error.full_message)
    exit! 1
  end

  def self.install
    need(NONCE.match?(/\A[0-9a-f]{32}\z/) && %w[new continue].include?(MODE) &&
         File.basename(ROOT) == MODE && File.basename(File.dirname(ROOT)) == REGION.downcase,
         "invalid isolated proof")
    save = File.realpath(ENV.fetch("BLUE_MAPID_FIVE_SAVES"))
    need(File.realpath(System.data_directory).casecmp?(save) &&
         File.realpath(SaveData::SAVE_DIR).casecmp?(save) &&
         SaveData.get_newest_save_slot == (MODE == "new" ? nil : "File A"),
         "runtime is outside its case-specific synthetic save location")
    TRACE.enable
  end

  TRACE = TracePoint.new(:call,:return) { |point| observe(point) }
end
