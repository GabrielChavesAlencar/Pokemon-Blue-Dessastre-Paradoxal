# Read-only observer for the installed title, identity screen and File A on hosted Windows.
module BlueMapIDRegionalIdentityQA
  STARTS = {"JOHTO"=>[1002,13,34],"HOENN"=>[2004,25,6],"SINNOH"=>[3000,9,8]}.freeze
  CHARACTERS = {"JOHTO"=>%w[HGSS_Ethan HGSS_Lyra], "HOENN"=>%w[ORAS_Brendan ORAS_May],
                "SINNOH"=>%w[PL_Lucas PL_Dawn]}.freeze
  TITLE_ORDER = %w[Decades Kanto Johto Hoenn Sinnoh].freeze
  MENU_INDEX = {"JOHTO"=>2,"HOENN"=>3,"SINNOH"=>4}.freeze
  ROOT = File.realpath(ENV.fetch("BLUE_MAPID_IDENTITY_PROOF"))
  NONCE = ENV.fetch("BLUE_MAPID_IDENTITY_NONCE")
  REGION = ENV.fetch("BLUE_MAPID_IDENTITY_REGION")
  MODE = ENV.fetch("BLUE_MAPID_IDENTITY_MODE")
  OPTION = Integer(ENV.fetch("BLUE_MAPID_IDENTITY_OPTION"))
  GRID_NAME = %w[A B].fetch(OPTION)
  KEYBOARD_NAME = %w[ax by].fetch(OPTION)
  POSITION = STARTS.fetch(REGION)
  CHARACTER = "trainer_PLAYER_TRAINER_#{CHARACTERS.fetch(REGION).fetch(OPTION)}"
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

  def self.identity
    expected = MODE == "new" ? @typed_name : ENV.fetch("BLUE_MAPID_IDENTITY_SAVED").split(",",2).last
    need([GRID_NAME,KEYBOARD_NAME].include?(expected) && $player && $player.character_ID.is_a?(Integer) &&
         $player.name == expected, "the real protagonist did not receive the chosen character and typed name")
    metadata = GameData::PlayerMetadata.get($player.character_ID)
    need(metadata.walk_charset == CHARACTER, "wrong regional protagonist graphics in the saved profile")
    [$player.character_ID,$player.name].join(",")
  end

  def self.check_field
    state = BlueRegions.snapshot
    need(pos == POSITION && state.values_at("initial","current") == [REGION,REGION] &&
         BlueMapIDLabRegionalStart.prologue_pending?(REGION) && $player.party.empty? &&
         $player.badge_count.zero?, "field moved, wrong region, or starter granted before the physical event")
    identity
  end

  def self.observe_title(t)
    call = t.event == :call
    r,m,b = t.self,t.method_id,t.binding
    if call && m == :pbChoose && r.is_a?(PokemonLoad_Scene) && !@title
      need(r.method(:pbChoose).owner == BlueKantoTitle::Scene,"expected native title")
      cmds = r.instance_variable_get(:@blue_kanto_commands)
      if MODE == "continue"
        order = r.instance_variable_get(:@blue_kanto_order)
        index = b.local_variable_get(:continue_idx)
        need(cmds.first.include?("File A") && order.first == index && index >= 0,
             "Continue did not show File A first")
        mark("title","File A")
      else
        need(cmds.first == _INTL("New Game"),"clean profile did not show New Game first")
        mark("title","New Game")
      end
      @title = true
    elsif defined?(CharacterSelectionScene) && r.is_a?(CharacterSelectionScene) && m == :pbMidScene
      need(MODE == "new" && @selected, "character selector outside the regional New Game")
      if call
        mark("character_enter",r.instance_variable_get(:@index))
        need(r.instance_variable_get(:@index) == 0 && r.instance_variable_get(:@overworld).size >= 2,
             "the native character selector did not open with two choices and index 0")
        choices = r.instance_variable_get(:@overworld)
        mark("character_options",choices.join("|"))
        @selector_index = choices.index(CHARACTER)
        need(@selector_index.is_a?(Integer), "authentic regional character is absent from the native menu")
        mark("character", @selector_index)
      else
        mark("character_return",t.return_value)
        need(t.return_value == @selector_index, "native character confirmed the wrong option")
        mark("choice", @selector_index)
      end
    elsif MODE == "continue"
      raise "Continue entered New Game" if call && r.equal?(BlueKantoTitle) && m == :choose_start_region
      raise "Continue reopened the name screen" if call && m == :pbTrainerName
      @started = @title if !call && r.equal?(Game) && m == :load
    elsif r.equal?(BlueKantoTitle) && m == :choose_start_region
      @menu_scope = call
      if call
        need(@title,"region menu before native title")
      else
        need(@region_choice && @request && t.return_value == :integrated,"region-only title did not accept New Game")
        @selected = true
      end
    elsif @menu_scope && m == :pbShowCommands && b.local_variable_defined?(:commands) &&
          b.local_variable_defined?(:defaultCmd)
      cmds = b.local_variable_get(:commands)
      if call
        need(!@menu && cmds.first(5) == TITLE_ORDER.map { |label| _INTL(label) } &&
             b.local_variable_get(:defaultCmd) == 0, "unexpected region or starter menu at title")
        @menu = cmds
        mark("region_menu","ready")
      elsif cmds.equal?(@menu)
        need(t.return_value == MENU_INDEX.fetch(REGION),"wrong native region choice")
        @region_choice = true
      end
    elsif !call && r.equal?(BlueMapIDLabRegionalStart) && m == :request_initial
      need(@menu_scope && @region_choice && t.return_value.equal?(true) &&
           b.local_variable_get(:region) == REGION,"invalid regional provider request")
      @request = true
    elsif !call && defined?(PokemonEntryScene2) && r.is_a?(PokemonEntryScene2) &&
          m == :pbChangeTab && @once["name_grid"] && !@once["typed_name"]
      mark("first_letter_tab",r.instance_variable_get(:@mode))
    elsif defined?(PokemonEntryScene2) && r.is_a?(PokemonEntryScene2) && m == :pbEntry
      need(@once["choice"],"name prompt opened before native character confirmation")
      if call
        need(r.instance_variable_get(:@cursorpos) == 0,"unexpected starting letter cursor")
        mark("name_grid","0")
      else
        @typed_name = t.return_value
        need(@typed_name == GRID_NAME,"grid did not return the typed name")
        mark("typed_name",@typed_name)
      end
    elsif defined?(PokemonEntryScene) && r.is_a?(PokemonEntryScene) && m == :pbEntry1
      need(@once["choice"],"name prompt opened before native character confirmation")
      if call
        @keyboard_entry = r.instance_variable_get(:@sprites).fetch("entry")
        initial = @keyboard_entry.text
        mark("keyboard_initial_hex",initial.b.unpack1("H*"))
        need(initial.empty?,"native keyboard did not open with an empty entry")
        mark("name_keyboard","native")
      else
        @typed_name = t.return_value
        mark("keyboard_return_hex",@typed_name.b.unpack1("H*"))
        need(@once["keyboard_full"] && @typed_name == KEYBOARD_NAME,
             "native keyboard did not return the committed typed name #{@typed_name.inspect}")
        mark("typed_name",@typed_name)
      end
    elsif !call && @keyboard_entry && r.equal?(@keyboard_entry) && m == :update
      typed = @keyboard_entry.text
      if typed.empty?
        need(!@once["keyboard_prefix"],"native keyboard became empty after typing started")
        if @once["keyboard_space"]
          mark("keyboard_cleared","empty")
        else
          @keyboard_empty_since ||= System.uptime
          mark("keyboard_ready","empty") if System.uptime - @keyboard_empty_since >= 0.35
        end
      elsif typed == " " && !@once["keyboard_prefix"] && !@once["keyboard_cleared"]
        # SDL can carry the actual native character-confirmation Space into the
        # keyboard widget. Only this exact one-character pre-typing state is recoverable.
        @keyboard_empty_since = nil
        mark("keyboard_space",typed.b.unpack1("H*"))
      else
        mark("keyboard_first_hex",typed.b.unpack1("H*"))
        need(!@once["keyboard_space"] || @once["keyboard_cleared"],
             "native keyboard started typing before the witnessed Space was cleared")
        if typed == KEYBOARD_NAME[0]
          mark("keyboard_prefix",typed)
        elsif typed == KEYBOARD_NAME
          need(@once["keyboard_prefix"],"native keyboard skipped the first typed-letter witness")
          mark("keyboard_full",typed)
        else
          mark("keyboard_unexpected_hex",typed.b.unpack1("H*"))
          need(false,"native keyboard buffer contained #{typed.inspect}, expected #{KEYBOARD_NAME.inspect}")
        end
      end
    elsif !call && r.equal?(Game) && m == :start_new
      need(@selected,"Game.start_new bypassed the regional menu")
      @started = true
    end
  end

  def self.observe_field
    need(@started,"field started without the native title")
    id = check_field
    if MODE == "continue"
      need($player.save_slot == "File A" && id == ENV.fetch("BLUE_MAPID_IDENTITY_SAVED"),
           "Continue changed the selected character/name or slot")
      mark("continued",id)
    else
      need(SaveData.get_newest_save_slot.nil? && @once["typed_name"],
           "first field was not reached from a fresh native name selection")
      @initial_identity = id
      mark("initial",id)
    end
  end

  def self.field_update
    return if $game_player.moving? || $game_player.jumping? || pbMapInterpreterRunning? ||
              $game_temp.message_window_showing
    mark("field_ready",POSITION.join(","))
    mark("round_trip_field",POSITION.join(",")) if MODE == "new" && pos == POSITION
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
      need(@once["save_slot"] && check_field == @initial_identity,"native File A save lacks the selected identity and pending physical starter")
      mark("saved","File A")
    end
  end


  def self.observe(t)
    unless @field
      if t.event == :call && t.method_id == :main && t.self.is_a?(Scene_Map)
        observe_field
        @field = true
      else
        observe_title(t)
      end
      return
    end
    if t.event == :return && t.method_id == :update && t.self.equal?($scene) && t.self.is_a?(Scene_Map)
      field_update
    end
    observe_save(t) if MODE == "new" && @once["round_trip_field"] && !@once["saved"]
  rescue StandardError => error
    File.binwrite(File.join(ROOT,"error.txt"),error.full_message)
    exit! 1
  end

  def self.install
    need(NONCE.match?(/\A[0-9a-f]{32}\z/) && %w[new continue].include?(MODE) && [0,1].include?(OPTION) &&
         File.basename(ROOT) == MODE && File.basename(File.dirname(ROOT)) == "#{REGION.downcase}-#{OPTION}",
         "invalid isolated proof")
    save = File.realpath(ENV.fetch("BLUE_MAPID_IDENTITY_SAVES"))
    need(File.realpath(System.data_directory).casecmp?(save) &&
         File.realpath(SaveData::SAVE_DIR).casecmp?(save) &&
         SaveData.get_newest_save_slot == (MODE == "new" ? nil : "File A"),
         "runtime is outside its case-specific synthetic save location")
    TRACE.enable
  end

  TRACE = TracePoint.new(:call,:return) { |point| observe(point) }
end
