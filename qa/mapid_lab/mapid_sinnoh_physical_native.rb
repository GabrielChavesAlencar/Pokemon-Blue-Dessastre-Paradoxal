# Read-only witnesses and footpaths, not a runtime game plugin.
module BlueMapIDSinnohPhysicalNative
  ROOT = File.realpath(ENV.fetch("BLUE_MAPID_SINNOH_PROOF"))
  NONCE = ENV.fetch("BLUE_MAPID_SINNOH_NONCE")
  MODE = ENV.fetch("BLUE_MAPID_SINNOH_MODE")
  REGION = "SINNOH".freeze
  TITLE_ORDER = %w[Decades Kanto Johto Hoenn Sinnoh].freeze
  START = [3000,9,8,2].freeze
  ACTORS = {
    "SN_NPC_MOTHER"=>[3001,8,7,"mother_intro"],
    "SN_NPC_BARRY_INTRO"=>[3003,7,7,"barry_intro"],
    "SN_NPC_ROWAN_BRIEFCASE"=>[3005,45,40,"rowan_briefcase_seen"],
  }.freeze
  TOUCH = {
    "SN_BEDROOM_TO_1F"=>[3000,10,8],
    "SN_1F_TO_TWINLEAF"=>[3001,8,11],
    "SN_TOWN_TO_BARRY_HOME"=>[3002,23,12],
    "SN_BARRY_HOME_TO_TOWN"=>[3003,7,11],
    "SN_LAKEFRONT_TO_LAKE_1"=>[3009,10,2],
    "SN_LAKEFRONT_TO_LAKE_2"=>[3009,11,2],
  }.freeze
  BALLS = {
    "SN_BALL_TURTWIG"=>[3005,44,38,:TURTWIG],
    "SN_BALL_CHIMCHAR"=>[3005,45,38,:CHIMCHAR],
    "SN_BALL_PIPLUP"=>[3005,46,38,:PIPLUP],
  }.freeze
  STEPS = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  SEAMS = {"TWINLEAF_R201"=>[3002,3004,8,2], "R201_LAKEFRONT"=>[3004,3009,4,4]}.freeze
  @once = {}
  @visited = []
  @serial = 1

  def self.need(ok, why)
    raise why unless ok
  end

  def self.mark(key, value)
    return if @once[key]
    path = File.join(ROOT,key+".txt")
    tmp = path+".tmp"
    File.open(tmp, "wbx") { |io| io.write("#{NONCE},#{value}\n") }
    File.rename(tmp,path)
    @once[key] = true
  end

  def self.pos
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.record
    $PokemonGlobal.blue_regions
  end

  def self.flags
    record.fetch("sinnoh_pilot", {})
  end

  def self.phase
    record.fetch("mapid_physical_prologue").fetch("phase")
  end

  def self.base_state_ok
    record.values_at("initial","current") == [REGION,REGION] &&
      record.fetch("travel_history", []).empty? && record.fetch("leagues").empty? &&
      $player.badge_count.zero?
  end

  def self.field_value
    pk = $player.party.first
    need(base_state_ok && phase == "starter_received" && $player.party.length == 1 &&
         pk.species == :TURTWIG && pk.level == 5 && !pk.fainted? &&
         flags.values_at("mother_intro","barry_intro","rowan_briefcase_seen","starter_received","starter") ==
           [true,true,true,true,"TURTWIG"], "Sinnoh physical starter state differs")
    [*pos, pk.species, pk.level, pk.personalID].join(",")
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
        need(@title, "regional choice outside native title")
        @region_scope = true
      else
        @region_scope = false
        need(@region_confirmed && @request_confirmed && t.return_value == :integrated,
             "native title did not select Sinnoh as an integrated start")
        @selected = true
      end
    elsif r.equal?(BlueMapIDLabRegionalStart) && m == :request_initial
      if call
        need(@region_scope && @region_confirmed && b.local_variable_get(:region) == REGION,
             "physical provider request not associated with the selected region")
      else
        need(t.return_value == true, "physical provider refused Sinnoh")
        @request_confirmed = true
      end
    elsif @region_scope && m == :pbShowCommands && b.local_variable_defined?(:commands) &&
          b.local_variable_defined?(:defaultCmd)
      commands = b.local_variable_get(:commands)
      if call
        need(!@region_menu && b.local_variable_get(:defaultCmd) == 0 &&
             commands.first(5) == TITLE_ORDER.map { |label| _INTL(label) },
             "unexpected regional title menu or an extra menu: #{commands.inspect}")
        @region_menu = commands
        mark("region_menu", "Decades,Kanto,Johto,Hoenn,Sinnoh,default=0")
      elsif commands.equal?(@region_menu)
        need(t.return_value == 4,"native region selection was not Sinnoh")
        @region_confirmed = true
      end
    elsif !call && r.equal?(Game) && m == :start_new
      need(@selected,"Game.start_new bypassed the actual region selector")
      @started = true
    end
  end

  def self.first_field
    need(@started, "native field did not follow actual New Game or Continue")
    if MODE == "continue"
      need($player.save_slot == "File A" && field_value == ENV.fetch("BLUE_MAPID_SINNOH_PRIOR_FIELD"),
           "cold Continue did not preserve the starter, identity, route flags, or position")
      mark("continued",field_value)
    else
      need([*pos,$game_player.direction] == START && base_state_ok && phase == "pending" &&
           $player.party.empty? && flags.empty? && SaveData.get_newest_save_slot.nil?,
           "Sinnoh did not start with an empty party at the audited bedroom coordinates")
      mark("initial",[*START,"party=0"].join(","))
    end
  end

  def self.event_for(name, spec, kind)
    return nil unless $game_map.map_id == spec.first
    found = $game_map.events.values.select { |ev| ev.name == name }
    need(found.length == 1, "missing/duplicated authored event: #{name}")
    ev = found.first
    need([ev.x,ev.y] == spec[1,2] &&
         (kind == "touch" ? [1,2].include?(ev.trigger) : ev.trigger == 0),
         "misplaced or replaced authored event: #{name}")
    ev
  end

  # All paths are suggestions from the live terrain. Only Windows keyboard
  # input moves or turns the real player. No transfers, writes or grants here.
  def self.route(goal)
    from = pos[1,2]
    blocked = $game_map.events.values.select { |ev| [1,2].include?(ev.trigger) }
                       .to_h { |ev| [[ev.x,ev.y],true] }
    if goal[:tile]
      blocked[goal[:tile]] = true
      # Keep every physical action target solid, even if the engine allows
      # passing through a graphic on an inactive page.
      goal.fetch(:actors, []).each { |loc| blocked[loc] = true }
    end
    queue = [[from,[]]]
    seen = {from=>true}
    cursor = 0
    while cursor < queue.length
      cell,path = queue[cursor]
      cursor += 1
      if goal[:edge] && goal[:edge].call(cell)
        return [path,goal.fetch(:forward)]
      end
      STEPS.each do |dir,(dx,dy)|
        nxt = [cell[0]+dx,cell[1]+dy]
        if nxt == goal[:tile]
          return [path,dir] if goal[:kind] == "touch" || !$game_player.passable?(*cell,dir)
        end
        next if blocked[nxt] || seen[nxt] || !$game_map.valid?(*nxt)
        next unless $game_player.passable?(*cell,dir)
        seen[nxt] = true
        queue << [nxt,path+[dir]]
      end
    end
    nil
  end

  def self.response
    request = File.join(ROOT,"request-#{@serial}.txt")
    return unless File.file?(request)
    nonce,name = File.binread(request).strip.split("|",2)
    need(nonce == NONCE, "unrelated native path query")
    heading = $game_player.direction
    info = ""
    itinerary = nil
    if SEAMS.key?(name)
      from,dest,dir,_ = SEAMS.fetch(name)
      if pos.first == from
        parser = lambda do |(x,y)|
          at_expected_border = case name
          when "TWINLEAF_R201" then x == 18 && y == 0
          when "R201_LAKEFRONT" then x == 0 && y.between?(4,25)
          end
          at_expected_border && $game_player.passable?(x,y,dir)
        end
        itinerary = route(edge: parser, forward: dir)
        info = "seam,#{dest}"
      end
    else
      spec = ACTORS[name] || TOUCH[name] || BALLS[name]
      need(spec, "not an audited Sinnoh route target: #{name}")
      kind = TOUCH[name] ? "touch" : "action"
      ev = event_for(name,spec,kind)
      if ev
        actors = (ACTORS.values + BALLS.values).select { |x| x.first == pos.first }.map { |x| x[1,2] }
        itinerary = route(tile: [ev.x,ev.y], kind: kind, actors: actors)
        info = [kind,ev.name,ev.id,ev.x,ev.y,ev.trigger].join(",")
      end
    end
    steps,direction = itinerary
    result = [NONCE,*pos,heading,info,Array(steps).join(","),direction].join("|")
    tmp = File.join(ROOT,"response-#{@serial}.tmp")
    File.open(tmp,"wbx") { |io| io.write(result) }
    File.rename(tmp,File.join(ROOT,"response-#{@serial}.txt"))
    @serial += 1
  end

  def self.field_update
    return if $game_player.moving? || $game_player.jumping? || pbMapInterpreterRunning? ||
              $game_temp.message_window_showing
    if MODE == "continue"
      mark("continued_ready",field_value)
      return
    end
    if @visited.last != pos.first
      @visited << pos.first
      mark("arrive_#{@visited.length}",pos.join(","))
    end
    if @once["ball_recorded"] && !@starter_field
      @starter_field = field_value
      mark("round_trip_field",pos.join(","))
      mark("starter_ready",@starter_field)
    end
    response unless @starter_field
  end

  def self.observe_actors(t)
    call = t.event == :call
    m,b = t.method_id,t.binding
    if t.self.equal?(BlueMapIDSinnohPrologueQA) && m == :actor
      name = b.local_variable_get(:name)
      spec = ACTORS.fetch(name)
      need(BlueMapIDSinnohPrologueQA.contact?(name,b.local_variable_get(:event_id),spec) &&
           $player.party.empty? && phase == "pending", "actor not reached naturally with empty party")
      if call
        mark("at_"+spec.last,pos.join(","))
      else
        need(t.return_value == true && flags[spec.last] == true,"original story actor failed: #{name}")
        mark(spec.last,pos.join(","))
      end
    elsif t.self.equal?(BlueMapIDSinnohPrologueQA) && m == :ball
      name = b.local_variable_get(:name)
      spec = BALLS.fetch(name)
      need(name == "SN_BALL_TURTWIG" && flags["rowan_briefcase_seen"] == true &&
           BlueMapIDSinnohPrologueQA.contact?(name,b.local_variable_get(:event_id),spec),
           "starter received without the expected physical ball and Rowan")
      if call
        need($player.party.empty? && phase == "pending", "pre-ball party was not empty")
        @ball_scope = true
        mark("at_ball",pos.join(","))
      else
        @ball_scope = false
        need(@once["ball_confirmed"] && t.return_value == :starter_recorded,
             "original ball did not grant its own starter: #{t.return_value.inspect}")
        mark("ball_recorded",field_value)
      end
    elsif @ball_scope && m == :pbConfirmMessage
      if call
        mark("ball_prompt",pos.join(","))
      else
        need(t.return_value == true,"native Poké Ball selection was not confirmed")
        mark("ball_confirmed",pos.join(","))
      end
    end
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
      need(@once["save_slot"] && field_value == @starter_field,"native File A save differs from physical starter field")
      mark("saved","File A")
    end
  end

  def self.observe(t)
    unless @field
      if t.event == :call && t.method_id == :main && t.self.is_a?(Scene_Map)
        first_field
        @field = true
      else
        observe_title(t)
      end
      return
    end
    if t.event == :return && t.method_id == :update && t.self.equal?($scene) && t.self.is_a?(Scene_Map)
      field_update
    end
    if MODE == "new"
      observe_actors(t) unless @once["ball_recorded"]
      observe_save(t) if @starter_field && !@once["saved"]
    end
  rescue StandardError => error
    File.binwrite(File.join(ROOT,"error.txt"),error.full_message)
    exit! 1
  end

  def self.install
    need(NONCE.match?(/\A[0-9a-f]{32}\z/) && %w[new continue].include?(MODE) &&
         File.basename(ROOT) == MODE && File.basename(File.dirname(ROOT)) == "blue-mapid-sinnoh-physical-native" &&
         ENV["BLUE_MAPID_PHYSICAL_PROLOGUE_QA"] == "1","invalid hosted physical starter proof")
    save = File.realpath(ENV.fetch("BLUE_MAPID_SINNOH_SAVES"))
    need(File.realpath(System.data_directory).casecmp?(save) &&
         File.realpath(SaveData::SAVE_DIR).casecmp?(save) &&
         SaveData.get_newest_save_slot == (MODE == "new" ? nil : "File A"),
         "runtime outside its hosted disposable Sinnoh save location")
    TRACE.enable
  end

  TRACE = TracePoint.new(:call,:return) { |point| observe(point) }
end
