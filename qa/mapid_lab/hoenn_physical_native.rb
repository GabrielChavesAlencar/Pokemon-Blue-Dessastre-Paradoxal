# Staged only in an owned GitHub-hosted Windows runtime. Not a production receipt.

module BlueMapIDHoennBirchPhysical
  def self.bind_verified_candidate!(game_dir:, proof_dir:, nonce:)
    raise "candidate bridge is already bound" if @bound
    raise "candidate bridge is not in its authorized hosted Windows action" unless
      ENV["GITHUB_ACTIONS"] == "true" && ENV["RUNNER_OS"] == "Windows" &&
      ENV["RUNNER_ENVIRONMENT"] == "github-hosted" && ENV["BLUE_MAPID_PHYSICAL_NATIVE_AUTHORIZED"] == "1" &&
      ENV["GITHUB_REPOSITORY"] == "GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal" &&
      ENV["GITHUB_REF"] == "refs/heads/qa/mapid-physical-starters" && RUBY_PLATFORM.match?(/mingw|mswin/)
    normalize = ->(path) { File.realpath(path).downcase.tr("\\", "/") }
    raise "candidate runtime or proof directory escaped its owned Windows scope" unless
      nonce.match?(/\A[0-9a-f]{32}\z/) && normalize.call(game_dir) == normalize.call(Dir.pwd) &&
      normalize.call(proof_dir).start_with?(normalize.call(ENV.fetch("RUNNER_TEMP")) + "/")
    # A strict wire format keeps this hosted-only witness independent of
    # JSON's optional native extension in the embedded mkxp-z Ruby.
    revision = ENV.fetch("GITHUB_SHA")
    fields = File.binread(File.join(proof_dir, "candidate.txt")).lines(chomp: true)
    raise "candidate marker/nonce/revision invalid" unless fields.size == 6 &&
      revision.match?(/\A[0-9a-f]{40}\z/) && fields.shift(3) == ["MAPID_HOENN_HOSTED_DISPOSABLE_V1", nonce, revision]
    digests = %w[2000 2001 2004].zip(fields).to_h do |mid, row|
      parts = row.split("=", -1)
      raise "candidate digest row invalid: #{mid}" unless parts.size == 2 && parts.first == mid
      [mid, parts.last]
    end
    algorithm = BlueMapIDHoennCandidateDigests
    algorithm.self_test!
    [TOWN, MAP, HOME].each do |map_id|
      expected = digests.fetch(map_id.to_s)
      raise "candidate map #{map_id} differs from its independently composed digest" unless
        expected.match?(/\A[0-9a-f]{64}\z/) && algorithm.sha256(File.binread(format("Data/Map%03d.rxdata",map_id))) == expected
    end
    mom = File.binread("Graphics/Characters/#{MOM}.png")
    raise "candidate mother sprite differs from its exact Git donor blob" unless
      mom.bytesize == 3075 && algorithm.sha1("blob #{mom.bytesize}\0".b + mom) == MOM_BLOB
    raise "candidate ball sprite differs from its exact donor" unless
      algorithm.sha256(File.binread("Graphics/Characters/Object_Ball.png")) == BALL_DIGEST
    raise "candidate opening provider is not available in the engine" unless provider_ready? && defined?(PokemonMapFactory)
    BlueHoennPilot.singleton_class.prepend(ExactGrantRecord)
    PokemonMapFactory.prepend(NorthGate)
    @bound = true
  end
end

# Native reader only. All moves, choices, confirmations, battle and save are
# external physical Windows inputs. The adapter above registers real source events.
module BlueMapIDHoennPhysicalQA
  REGION = "HOENN".freeze
  HOME = [2004,25,6].freeze
  SPECIES = :MUDKIP
  STEPS = {2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  ROOT = File.realpath(ENV.fetch("BLUE_MAPID_FIVE_PROOF"))
  NONCE = ENV.fetch("BLUE_MAPID_FIVE_NONCE")
  MODE = ENV.fetch("BLUE_MAPID_FIVE_MODE")
  @marks = {}

  def self.need(condition, explanation)
    raise explanation unless condition
  end

  def self.mark(key, value)
    return if @marks[key]
    filename = File.join(ROOT, key + ".txt")
    File.open(filename + ".tmp", "wbx") { |f| f.write("#{NONCE},#{value}\n") }
    File.rename(filename + ".tmp", filename)
    @marks[key] = true
  end

  def self.install
    need(%w[new continue].include?(MODE) && File.basename(ROOT) == MODE &&
         File.basename(File.dirname(ROOT)) == "hoenn", "wrong scoped Hoenn temporary case")
    save = File.realpath(ENV.fetch("BLUE_MAPID_FIVE_SAVES"))
    need(File.realpath(System.data_directory).casecmp?(save) && File.realpath(SaveData::SAVE_DIR).casecmp?(save) &&
         SaveData.get_newest_save_slot == (MODE == "new" ? nil : "File A"), "unexpected native save location")
    if ENV["BLUE_MAPID_HOENN_RELEASE_OBSERVE"] == "1"
      need(!ENV.key?("BLUE_MAPID_PHYSICAL_PROLOGUE_QA") && defined?(BlueMapIDHoennPhysicalRelease) &&
           BlueMapIDHoennPhysicalRelease.ready?, "real installed Hoenn provider was not ready before native title")
    else
      need(BlueMapIDHoennBirchPhysical.bind_verified_candidate!(
        game_dir: ENV.fetch("BLUE_MAPID_HOENN_GAME"), proof_dir: ROOT, nonce: NONCE),
        "exact disposable Hoenn bridge binding failed")
    end
    TRACE.enable
  end

  def self.pos
    [$game_map.map_id,$game_player.x,$game_player.y]
  end

  def self.state
    $PokemonGlobal.blue_regions
  end

  def self.flags
    state.fetch("hoenn_pilot", {})
  end

  def self.phase
    state.fetch(BlueMapIDLabRegionalStart::PROLOGUE)
  end

  def self.regional_field!
    need(BlueRegions.active? && state.values_at("initial","current") == [REGION,REGION] &&
         state.fetch("travel_history", []).empty? && state.fetch("leagues").empty? &&
         $player.badge_count.zero?, "native field is not the intended clean Hoenn progression")
  end

  def self.partner_id
    regional_field!
    pokemon = $player.party.first
    need($player.party.length == 1 && pokemon.species == SPECIES && pokemon.level == 5 &&
         !pokemon.fainted? && phase == {"version"=>1,"region"=>REGION,"phase"=>"complete","starter"=>SPECIES.to_s} &&
         flags.values_at("clock_set","met_mother","birch_rescued","met_birch","starter") ==
           [true,true,true,true,SPECIES.to_s] && !flags.key?("birch_rescue_active"),
         "native Birch grant/rescue or earlier home events were not preserved")
    pokemon.personalID.to_s
  end

  def self.observe_title(t,r,m,b,call)
    if call && r.is_a?(PokemonLoad_Scene) && m == :pbChoose && !@title
      need(r.method(:pbChoose).owner == BlueKantoTitle::Scene,"wrong title hook for native choice")
      commands = r.instance_variable_get(:@blue_kanto_commands)
      if MODE == "continue"
        index = b.local_variable_get(:continue_idx)
        need(commands.first.include?("File A") && r.instance_variable_get(:@blue_kanto_order).first == index &&
             index >= 0, "native Continue didn't put File A first")
        mark("title","File A")
      else
        need(commands.first == _INTL("New Game"),"empty profile didn't show New Game first")
        mark("title","New Game")
      end
      @title = true
    elsif MODE == "continue"
      raise "Continue revisited the region picker" if call && r.equal?(BlueKantoTitle) && m == :choose_start_region
      @started = @title if !call && r.equal?(Game) && m == :load
    elsif r.equal?(BlueKantoTitle) && m == :choose_start_region
      if call
        need(@title,"region menu before native title")
        @choice_scope = true
      else
        @choice_scope = false
        need(@region_choice && @requested && t.return_value == :integrated,"Hoenn selection was not accepted")
        @selected = true
      end
    elsif @choice_scope && m == :pbShowCommands && b.local_variable_defined?(:commands) &&
          b.local_variable_defined?(:defaultCmd)
      commands = b.local_variable_get(:commands)
      if call
        need(!@choices && b.local_variable_get(:defaultCmd) == 0 &&
             commands.first(5) == %w[Decades Kanto Johto Hoenn Sinnoh].map { |s| _INTL(s) },
             "unexpected New Game menu or apparent title starter prompt: #{commands.inspect}")
        @choices = commands
        mark("region_menu","Decades,Kanto,Johto,Hoenn,Sinnoh,default=0")
      elsif @choices.equal?(commands)
        need(t.return_value == 3,"native region cursor selected #{t.return_value}, not Hoenn")
        @region_choice = true
      end
    elsif r.equal?(BlueMapIDLabRegionalStart) && m == :request_initial && !call
      need(@choice_scope && @region_choice && b.local_variable_get(:region) == REGION &&
           t.return_value.equal?(true), "invalid regional provider request")
      @requested = true
    elsif !call && r.equal?(Game) && m == :start_new
      @started = @selected
    end
  end

  def self.identity
    [$player.character_ID, $player.name.b.unpack1("H*")].join(",")
  end

  def self.first_field
    need(@started, "map scene without native New Game or Continue")
    regional_field!
    if MODE == "new"
      need(pos == HOME && $game_player.direction == 2 && $player.party.empty? &&
           phase == {"version"=>1,"region"=>REGION,"phase"=>"pending"} &&
           SaveData.get_newest_save_slot.nil?, "starter granted before physical event or incorrect bedroom spawn")
      if ENV["BLUE_MAPID_HOENN_FIXES_QA"] == "1"
        need(@marks["character"] && @chosen_identity == identity && $player.party.empty?,
             "initial field lost the selected name or character")
      end
      mark("initial","HOENN,2004,25,6,2,empty")
    else
      continue_id = ENV.fetch("BLUE_MAPID_FIVE_PARTY_ID")
      continued_from = ENV.fetch("BLUE_MAPID_HOENN_SAVED_POINT")
      need($player.save_slot == "File A" && pos.join(",") == continued_from &&
           partner_id == continue_id, "cold Continue changed Hoenn partner or save position")
      if ENV["BLUE_MAPID_HOENN_FIXES_QA"] == "1"
        need(identity == ENV.fetch("BLUE_MAPID_HOENN_IDENTITY") && !@marks["character"],
             "Continue changed the protagonist or reopened selection")
        mark("identity_continued", identity)
      end
      mark("continued", ["File A",REGION,*pos,SPECIES,5,continue_id].join(","))
    end
  end

  def self.observe_bridge(t,r,m,b,call)
    if r.equal?(BlueMapIDHoennBirchPhysical)
      case m
      when :home_denied
        if !call && t.return_value.equal?(true)
          need($player.party.empty? && !flags["met_mother"] && flags["clock_set"] && pos[0] == 2004, "wrong blocked exit")
          mark("blocked_exit",pos.join(","))
        end
      when :home_clock
        if !call && t.return_value.equal?(true)
          need(pos == [2004,26,4] && flags["clock_set"] && !flags["met_mother"] && $player.party.empty?,
               "clock completion did not come from its own inspected offset")
          mark("clock",pos.join(","))
        end
      when :home_mother
        if !call && t.return_value.equal?(true)
          positions = ENV["BLUE_MAPID_HOENN_FIXES_QA"] == "1" ? [[2004,3,8],[2004,5,8]] : [[2004,4,9]]
          need(@marks["clock"] && positions.include?(pos) && flags["met_mother"] && $player.party.empty?,
               "mother completion did not follow the clock")
          mark("mother",pos.join(","))
        end
      when :home_exit_allowed?
        if !call && t.return_value.equal?(true)
          need(@marks["mother"] && $player.party.empty?, "home exit was allowed prematurely")
          @exit = true
        end
      when :rescue
        if !call && t.return_value.equal?(true) && !@marks["ball_open"]
          mark("seam",pos.join(",")) if @marks["left_home"] && pos[0] == 2001
          need(@marks["seam"] && flags["birch_rescue_active"] && $player.party.empty? &&
               ([2001,10,18] == pos || [2001,11,18] == pos), "Birch rescue began somewhere other than its touch event")
          mark("birch",pos.join(","))
        end
      when :choose
        if call
          need(@marks["birch"] && $player.party.empty? && pos == [2001,10,17] &&
               $game_player.direction == 8 && b.local_variable_get(:species) == SPECIES, "wrong physical ball")
          mark("ball_open",pos.join(","))
        elsif t.return_value.equal?(true)
          need(@marks["battle_end"],"native Birch marked complete without completed native battle")
          @partner = partner_id
          mark("rescue_done",[pos.join(","),@partner].join(","))
        end
      end
    elsif r.equal?(BlueMapIDLabRegionalStart) && m == :record_prologue_starter! && !call
      mon = b.local_variable_get(:mon)
      need(@marks["ball_open"] && t.return_value.equal?(true) && mon.equal?($player.party.first) &&
           mon.species == SPECIES && mon.level == 5, "wrong object from exact physical grant")
      mark("native_grant",[mon.species, mon.level, mon.personalID].join(","))
    elsif r.equal?(WildBattle) && m == :start && !call && @marks["native_grant"] && !@marks["rescue_done"]
      need(t.return_value.equal?(true), "native Zigzagoon rescue did not result in victory")
    end
  end

  def self.battle(t,r,m,b,call)
    if r.is_a?(Battle::Scene) && m == :pbCommandMenuEx
      @battle_command = call
      if call
        native = r.instance_variable_get(:@battle)
        foe = native.battlers[1]
        need(foe.species == :ZIGZAGOON && foe.level == 2,"unexpected opponent in native Birch rescue")
        mark("battle_enemy","ZIGZAGOON,2")
        actor = $player.party.first
        @turn = (@turn || 0) + 1
        mark("battle_turn_#{@turn}",[actor.hp,actor.totalhp,0,r.instance_variable_get(:@lastCmd).first].join(","))
      else
        mark("battle_selected_#{@turn}",t.return_value)
      end
    elsif r.is_a?(Battle::Scene) && m == :pbFightMenu
      @fight_command = call
      if call
        target = r.instance_variable_get(:@battle).battlers.first.moves.map(&:id).index(:TACKLE)
        need(target,"native Mudkip can't use Tackle")
        mark("battle_attack_#{@turn}",target)
      end
    elsif r.is_a?(Battle::Scene) && m == :pbUpdate && !call
      sprites = r.instance_variable_get(:@sprites)
      if @battle_command && (w = sprites["commandWindow"]) && w.visible
        mark("battle_cursor_#{@turn}_#{w.index}","visible")
      elsif @fight_command && (w = sprites["fightWindow"]) && w.visible
        mark("battle_move_#{@turn}_#{w.index}","visible")
      end
    elsif r.is_a?(Battle) && m == :pbEndOfBattle && !call
      need(r.decision == 1 && @marks["battle_enemy"], "the actual rescue battle was not won")
      mark("battle_end","victory")
    end
  end

  def self.observe_save(t,r,m,b,call)
    if defined?(VoltseonsPauseMenu) && r.is_a?(VoltseonsPauseMenu) && m == :update && !call
      entries = r.instance_variable_get(:@entries)
      selected = r.instance_variable_get(:@current_selection)
      need(phase == {"version"=>1,"region"=>REGION,"phase"=>"complete","starter"=>SPECIES.to_s},
           "save opened without a completed real Birch rescue")
      unless @save_handler
        MenuHandlers.each(:pause_menu) { |key,entry| @save_handler = entry.fetch("effect") if key == :save }
      end
      ids = entries.each_index.select { |i| entries[i].fetch(:proc).equal?(@save_handler) } if @save_handler
      need(ids && ids.length == 1 && selected.is_a?(Integer) && selected.between?(0,entries.length-1),
           "native pause menu does not contain one enabled Save: rows=#{entries.length} selected=#{selected}")
      mark("pause_open","native")
      if @last_selection != selected
        @last_selection = selected
        @pause_count ||= 0
        mark("pause_#{@pause_count}", [selected,ids.first,entries.length].join(","))
        @pause_count += 1
      end
    elsif r.is_a?(PokemonSaveScreen) && m == :slotSelectCommands && call
      label = b.local_variable_get(:choices).fetch(b.local_variable_get(:defaultCmd))
      need(label == "File A","native save did not begin at File A")
      mark("save_slot",label)
    elsif !call && r.equal?(Game) && m == :save && t.return_value == true &&
          b.local_variable_defined?(:slot) && b.local_variable_get(:slot) == "File A"
      need(@marks["save_slot"] && partner_id == @partner,"native File A save lost the physical starter")
      mark("saved","File A")
    end
  end

  def self.update
    return if $game_player.moving? || $game_player.jumping? || pbMapInterpreterRunning? ||
              $game_temp.message_window_showing
    if MODE == "continue"
      mark("field_ready",pos.join(","))
      return
    end
    if ENV["BLUE_MAPID_HOENN_VERIFIED_BGM_QA"] == "1"
      map_id = $game_map.map_id
      expected = {2004 => "BLUE_HOENN_Littleroot", 2000 => "BLUE_HOENN_Littleroot",
                  2001 => "BLUE_HOENN_f4e32dc5c357be3d"}[map_id]
      active = BlueMusic.current_bgm if expected && defined?(BlueMusic)
      if active && active.respond_to?(:name) && active.name == expected
        mark("verified_bgm_#{map_id}", expected)
      end
    end
    mark("field_ready",pos.join(","))
    mark("downstairs",pos.join(",")) if pos == [2004,10,5] && @marks["clock"]
    if @exit && pos[0] == 2000
      need($player.party.empty?, "starter granted by home exit")
      mark("left_home",pos.join(","))
    end
    if pos[0] == 2001 && @marks["left_home"]
      need(@marks["native_grant"] || $player.party.empty?, "starter granted by the Littleroot seam")
      mark("seam",pos.join(","))
    end
    mark("rival_return","victory") if @partner
    mark("round_trip_field",pos.join(",")) if @partner
    @serial ||= 1
    path = File.join(ROOT,"request-#{@serial}.txt")
    return unless File.file?(path)
    nonce, mid, event, action = File.binread(path).strip.split("|",4)
    need(nonce == NONCE && %w[touch use edge use_side].include?(action),"bad read-only route request")
    target = nil
    steps = final = nil
    if Integer(mid) == pos.first
      if action == "edge"
        need(event == "north" && pos.first == 2000, "wrong physical seam request")
        steps, final = route(nil,action)
      else
        target = $game_map.events.fetch(Integer(event))
        steps, final = route(target,action)
      end
    end
    info = target && [target.id,target.name,target.x,target.y,target.trigger]
    output = [NONCE,*pos,$game_player.direction,Array(info).join(","),Array(steps).join(","),final].join("|")
    dst = File.join(ROOT,"response-#{@serial}.txt")
    File.open(dst + ".tmp","wbx") { |f| f.write(output) }
    File.rename(dst + ".tmp",dst)
    @serial += 1
  end

  def self.route(target,action)
    from = pos.drop(1)
    tile = target && [target.x,target.y]
    forbidden = $game_map.events.values.select { |event| [1,2].include?(event.trigger) }
      .to_h { |event| [[event.x,event.y],true] }
    queue, visited = [[from,[]]], {from=>true}
    until queue.empty?
      cell, path = queue.shift
      return [path,8] if action == "edge" && [10,11].include?(cell[0]) && cell[1] == 0
      STEPS.each do |dir,(dx,dy)|
        dest = [cell[0]+dx,cell[1]+dy]
        if tile == dest
          # Bump a solid door from above or interact with the clock/Mom/ball from below.
          return [path,dir] if action == "touch" && (![3,4].include?(target.id) || pos[0] != 2004 || dir == 2)
          return [path,dir] if action == "use" && dir == 8
          return [path,dir] if action == "use_side" && [4,6].include?(dir)
          next
        end
        next if forbidden[dest] || visited[dest] || !$game_map.valid?(*dest)
        next unless $game_player.passable?(*cell,dir)
        visited[dest] = true
        queue << [dest,path+[dir]]
      end
    end
    nil
  end

  def self.observe(t)
    r,m,b,call = t.self,t.method_id,t.binding,t.event == :call
    unless @field
      if call && m == :main && r.is_a?(Scene_Map)
        first_field
        @field = true
      else
        if ENV["BLUE_MAPID_HOENN_FIXES_QA"] == "1"
          if call && defined?(CharacterSelectionScene) && r.is_a?(CharacterSelectionScene) && m == :pbMidScene
            need(MODE == "new", "Continue opened character selection")
            mark("character", "native")
          elsif call && defined?(PokemonEntryScene2) && r.is_a?(PokemonEntryScene2) && m == :pbEntry
            mark("name_cursor",b.local_variable_defined?(:cursorpos) ? b.local_variable_get(:cursorpos) : r.instance_variable_get(:@cursorpos))
          elsif call && defined?(PokemonEntryScene) && r.is_a?(PokemonEntryScene) && m == :pbEntry
            mark("name_keyboard", "native")
          elsif !call && m == :pbTrainerName && @marks["character"]
            need($player.name.is_a?(String) && !$player.name.strip.empty?, "empty name from native menu")
            @chosen_identity = identity
            mark("identity", @chosen_identity)
          end
        end
        observe_title(t,r,m,b,call)
      end
      return
    end
    update if !call && m == :update && r.equal?($scene) && r.is_a?(Scene_Map)
    return if MODE == "continue"
    observe_bridge(t,r,m,b,call)
    battle(t,r,m,b,call) if @marks["native_grant"] && !@marks["rescue_done"]
    observe_save(t,r,m,b,call) if @marks["round_trip_field"] && !@marks["saved"]
  rescue StandardError => e
    File.binwrite(File.join(ROOT,"error.txt"),e.full_message)
    exit! 1
  end

  TRACE = TracePoint.new(:call,:return) { |t| observe(t) }
end
