# Read-only observer. The game receives only real keyboard input in hosted QA.
module BlueMapIDJohtoPhysicalQA
  START = [1002,13,34].freeze
  LAB = [1074,10,11].freeze
  RETURN = [1002,5,22].freeze
  STEPS = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  TITLE_ORDER = %w[Decades Kanto Johto Hoenn Sinnoh].freeze
  ROOT = File.realpath(ENV.fetch("BLUE_MAPID_JOHTO_PHYSICAL_PROOF"))
  NONCE = ENV.fetch("BLUE_MAPID_JOHTO_PHYSICAL_NONCE")
  MODE = ENV.fetch("BLUE_MAPID_JOHTO_PHYSICAL_MODE")
  @once = {}
  @serial = 1

  def self.need(ok, why)
    raise why unless ok
  end

  def self.mark(key,value)
    return if @once[key]
    @once[key] = true
    name = File.join(ROOT,key+".txt")
    File.open(name+".tmp","wbx") { |io| io.write("#{NONCE},#{value}\n") }
    File.rename(name+".tmp",name)
  end

  def self.pos
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.state
    state = BlueRegions.snapshot
    need(state.values_at("initial","current") == %w[JOHTO JOHTO] && BlueRegions.active? &&
         state.fetch("travel_history",[]).empty? && state.fetch("leagues").empty? &&
         $player.badge_count.zero?, "wrong campaign, progress or travel state: #{state.inspect}")
    state
  end

  def self.phase?(phase)
    raw = $PokemonGlobal.blue_regions.fetch(BlueMapIDLabRegionalStart::PROLOGUE, nil)
    expect = {"version"=>1,"region"=>"JOHTO","phase"=>phase}
    expect["starter"] = "CHIKORITA" unless phase == "pending"
    raw == expect
  end

  def self.partner
    state
    p = $player.party.first
    need($player.party.size == 1 && p.species == :CHIKORITA && p.level == 5 && !p.fainted?,
         "wrong real partner: #{$player.party.map { |mon| [mon.species,mon.level] }.inspect}")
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
        need(cmds.first.include?("File A") && order.first == index && index >= 0,"Continue did not offer File A first")
        mark("title","File A")
      else
        need(cmds.first == _INTL("New Game"),"clean profile did not offer New Game")
        mark("title","New Game")
      end
      @title = true
    elsif r.equal?(BlueKantoTitle) && m == :choose_start_region
      need(MODE == "new" && @title,"Continue entered New Game selection")
      @region_scope = call
      unless call
        need(@region_selected && @request && t.return_value == :integrated,"wrong native title selection")
        @selected = true
      end
    elsif MODE == "new"
      if r.equal?(BlueMapIDLabRegionalStart) && m == :request_initial && !call
        need(@region_selected && t.return_value == true && b.local_variable_get(:region) == "JOHTO",
             "regional provider did not accept Johto")
        @request = true
      elsif @region_scope && m == :pbShowCommands && b.local_variable_defined?(:commands) && b.local_variable_defined?(:defaultCmd)
        labels = b.local_variable_get(:commands)
        if call
          need(!@region_menu && b.local_variable_get(:defaultCmd) == 0 &&
               labels.first(5) == TITLE_ORDER.map { |label| _INTL(label) },
               "title showed a second menu or unexpected options #{labels.inspect}")
          @region_menu = labels
          mark("region_menu","Decades,Kanto,Johto,Hoenn,Sinnoh,default=0")
        elsif labels.equal?(@region_menu)
          need(t.return_value == 2,"Johto was not selected by native input")
          @region_selected = true
        end
      elsif !call && r.equal?(Game) && m == :start_new
        need(@selected,"native New Game bypassed region-only title")
        @started = true
      end
    elsif !call && r.equal?(Game) && m == :load
      need(@title,"Continue bypassed its native title")
      @started = true
    end
  end

  def self.observe_cutscene(t)
    return unless defined?(BlueJohtoElmMapIDPrologue) && t.self.equal?(BlueJohtoElmMapIDPrologue)
    m, b = t.method_id, t.binding
    call = t.event == :call
    case m
    when :elm
      need(pos.first == 1074 && b.local_variable_get(:id) == 2 && $player.party.empty?,
           "Elm was not the actual lab actor with an empty party")
      if call
        mark("elm_open","1074,2")
      else
        need(@once["elm_open"] && t.return_value == true,"Elm introduction did not finish")
        mark("elm_done","1074,2")
      end
    when :ball
      need(@once["elm_done"] && pos.first == 1074 && b.local_variable_get(:id) == 3 &&
           b.local_variable_get(:species) == :CHIKORITA,"wrong physical Poké Ball actor or missing Elm introduction")
      if call
        need($player.party.empty? && BlueMapIDLabRegionalStart.prologue_pending?("JOHTO"),"already started before the ball")
        mark("ball_open","1074,3,CHIKORITA")
      else
        need(t.return_value == true && @once["ball_open"] &&
             !BlueMapIDLabRegionalStart.prologue_pending?("JOHTO") &&
             BlueMapIDLabRegionalStart.prologue_in_progress?("JOHTO") && phase?("starter_received"),"real Poké Ball did not commit exactly once")
        @id = partner
        mark("ball_done","CHIKORITA,5,"+@id)
      end
    end
  end

  def self.target(map,event,action)
    candidates = $game_map.events
    id, coords, name, trigger = case [map,event,action]
    when [1002,"1","touch"] then [1,[5,21],"JH_TOWN_TO_ELM_LAB",[1,2]]
    when [1074,"2","use"] then [2,[10,4],"JH_NPC_ELM",[0]]
    when [1074,"3","use"] then [3,[7,7],"JH_STARTER_CHIKORITA",[0]]
    when [1074,"exit","touch"] then [nil,[9,12],nil,[1,2]]
    else raise "unknown native Johto route target"
    end
    matches = candidates.values.select { |e| (!id || e.id == id) && [e.x,e.y] == coords &&
                                               (!name || e.name == name) && trigger.include?(e.trigger) }
    need(matches.length == 1,"real Johto target absent or ambiguous: #{[map,event,action].inspect}")
    matches.first
  end

  def self.route(ev)
    tile = [ev.x,ev.y]
    blocked = $game_map.events.values.to_h { |e| [[e.x,e.y],true] }
    from = pos.drop(1)
    queue = [[from,[]]]
    seen = {from=>true}
    until queue.empty?
      cell,path = queue.shift
      STEPS.each do |dir,(dx,dy)|
        n = [cell[0]+dx,cell[1]+dy]
        return [path,dir] if n == tile
        next if blocked[n] || seen[n] || !$game_map.valid?(*n) || !$game_player.passable?(cell[0],cell[1],dir)
        return nil if path.length >= 65
        seen[n] = true
        queue << [n,path+[dir]]
      end
    end
    nil
  end

  def self.field_update
    return if $game_player.moving? || $game_player.jumping? || pbMapInterpreterRunning? ||
              $game_temp.message_window_showing
    point = pos
    if MODE == "continue"
      return if @once["continued"]
      need(@started && point == RETURN && $player.save_slot == "File A" &&
           partner == ENV.fetch("BLUE_MAPID_JOHTO_PHYSICAL_PARTY_ID") &&
           !BlueMapIDLabRegionalStart.prologue_in_progress?("JOHTO") && phase?("complete"),"cold Continue differs")
      mark("continued","File A,1002,5,22,CHIKORITA,5,"+partner)
      return
    end
    unless @once["initial"]
      state
      need(@started && point == START && $game_player.direction == 2 && $player.party.empty? &&
           BlueMapIDLabRegionalStart.prologue_pending?("JOHTO") && phase?("pending") && SaveData.get_newest_save_slot.nil?,
           "expected native empty-team New Bark start, got #{point.inspect}")
      mark("initial","1002,13,34,2,party=0")
    end
    if point == LAB && !@once["lab"]
      need($game_player.direction == 2 && $player.party.empty? &&
           BlueMapIDLabRegionalStart.prologue_pending?("JOHTO"),"lab entrance mutated empty prologue")
      mark("lab",point.join(","))
    elsif point == RETURN && @id
      need(partner == @id && !BlueMapIDLabRegionalStart.prologue_in_progress?("JOHTO") && phase?("complete"),
           "native return lost the partner or did not close the prologue")
      mark("round_trip_field",point.join(","))
    end
    path = File.join(ROOT,"request-#{@serial}.txt")
    return unless File.file?(path)
    nonce,map,event,action = File.binread(path).strip.split("|",4)
    need(nonce == NONCE,"foreign Johto route request")
    ev = target(point.first,event,action) if Integer(map) == point.first
    steps, final = route(ev) if ev
    info = ev && [ev.id,ev.name.gsub(/[|\r\n]/," "),ev.x,ev.y,ev.trigger]
    result = [NONCE,*point,$game_player.direction,Array(info).join(","),Array(steps).join(","),final]
    out = File.join(ROOT,"response-#{@serial}.txt")
    File.open(out+".tmp","wbx") { |io| io.write(result.join("|")) }
    File.rename(out+".tmp",out)
    @serial += 1
  end

  def self.observe_save(t)
    r,m,b = t.self,t.method_id,t.binding
    call = t.event == :call
    if defined?(VoltseonsPauseMenu) && r.is_a?(VoltseonsPauseMenu) && m == :update && !call
      mark("pause_open","native")
      selected = r.instance_variable_get(:@current_selection)
      if @pause_last != selected
        @pause_last = selected
        MenuHandlers.each(:pause_menu) { |key,entry| @save_handler = entry.fetch("effect") if key == :save } unless @save_handler
        entry = r.instance_variable_get(:@entries).fetch(selected)
        @pause_count ||= 0
        mark("pause_#{@pause_count}",entry.fetch(:proc).equal?(@save_handler) ? "Save" : "other")
        @pause_count += 1
      end
    elsif r.is_a?(PokemonSaveScreen) && m == :slotSelectCommands && call
      label = b.local_variable_get(:choices).fetch(b.local_variable_get(:defaultCmd))
      need(label == "File A","unexpected first native save slot")
      mark("save_slot",label)
    elsif !call && r.equal?(Game) && m == :save && t.return_value == true &&
          b.local_variable_defined?(:slot) && b.local_variable_get(:slot) == "File A"
      need(@once["save_slot"] && pos == RETURN && partner == @id,"wrong save after real exit")
      mark("saved","File A")
    end
  end

  def self.observe(t)
    if t.event == :call && t.method_id == :main && t.self.is_a?(Scene_Map)
      @field = true
    elsif !@field
      need(t.method_id != :pbAddToPartySilent, "starter grant was attempted before the physical scene") if MODE == "new"
      observe_title(t)
      return
    end
    if t.event == :return && t.method_id == :update && t.self.equal?($scene) && t.self.is_a?(Scene_Map)
      field_update
    end
    return unless MODE == "new"
    observe_cutscene(t) unless @once["ball_done"]
    observe_save(t) if @once["round_trip_field"] && !@once["saved"]
  rescue StandardError => error
    File.binwrite(File.join(ROOT,"error.txt"),error.full_message)
    exit! 1
  end

  def self.install
    need(NONCE.match?(/\A[0-9a-f]{32}\z/) && %w[new continue].include?(MODE) &&
         File.basename(ROOT) == MODE && File.basename(File.dirname(ROOT)) == "johto","invalid isolated proof")
    save = File.realpath(ENV.fetch("BLUE_MAPID_JOHTO_PHYSICAL_SAVES"))
    need(File.realpath(System.data_directory).casecmp?(save) && File.realpath(SaveData::SAVE_DIR).casecmp?(save) &&
         SaveData.get_newest_save_slot == (MODE == "new" ? nil : "File A"),
         "native run is outside the case-specific disposable save location")
    TRACE.enable
  end

  TRACE = TracePoint.new(:call,:return) { |ev| observe(ev) }
end
