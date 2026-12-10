# A separate regional Hall of Fame entry serialized in the native same-adventure
# slot. The global Hall list, count, UI registration and League state are not used.
module BlueJohtoRegionalHall
  KEY = "johto_regional_hall_v1".freeze
  PREFIX = "JH_J18_JOHTO_HALL_".freeze
  MACHINE = [7, 3].freeze
  START = [7, 8, 8].freeze

  def self.register(lance, hall, gate, recorder)
    return false unless defined?(BlueJohtoEliteSeries) && defined?(BlueJohtoTohjoFalls) &&
                        [lance, hall].all? { |id| BlueJohtoTohjoFalls.mid?(id) } && lance != hall &&
                        [gate, recorder].all? { |id| id.is_a?(Integer) && id.positive? } &&
                        defined?(pbRgssExists?) &&
                        [lance, hall].all? { |id| pbRgssExists?(format("Data/Map%03d.rxdata", id)) }
    plan = [lance, hall, gate, recorder].freeze
    return @binding == plan if @binding
    @binding = plan
    true
  end

  def self.context
    return nil unless @binding && BlueJohtoEliteSeries.champion_defeated? && defined?(BlueJohtoPilot) &&
                      BlueJohtoPilot.regional_state
    local = BlueJohtoPilot.progress
    series = BlueJohtoEliteSeries.receipt(local)
    party = BlueJohtoEliteSeries.winning_party
    return nil unless local.is_a?(Hash) && series && party
    [local, series, party]
  end

  def self.actor(mid, id, name, at)
    return nil unless $game_map && $game_map.map_id == mid
    ev = $game_map.events[id]
    ev if ev && ev.respond_to?(:name) && ev.name == PREFIX + name && [ev.x, ev.y] == at
  end

  def self.door
    actor(@binding[0], @binding[2], "DOOR", [8, 2]) if @binding
  end
  private_class_method :door

  def self.door_here?
    door && $game_player && [$game_player.x, $game_player.y] == [8, 2]
  end

  def self.same_entry_context?(initial)
    current = context
    current && current[0].equal?(initial[0]) && current[1].equal?(initial[1])
  end
  private_class_method :same_entry_context?

  def self.enter
    initial = context
    portal, avatar = door, $game_player
    return false unless initial && portal && door_here? && !@busy &&
                        defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    goal = [@binding[1], *START]
    entered = false
    @busy = true
    begin
      pbFadeOutIn do
        next unless same_entry_context?(initial) && door.equal?(portal) &&
                    $game_player.equal?(avatar) && door_here?
        BlueRegionTravel.move_to(goal)
        entered = $game_map && $game_player.equal?(avatar) && same_entry_context?(initial) &&
                  [$game_map.map_id, $game_player.x, $game_player.y, $game_player.direction] == goal
      end
    ensure
      @busy = false
    end
    !!entered
  end

  def self.machine
    return nil unless @binding
    actor(@binding[1], @binding[3], "RECORDER", MACHINE)
  end

  def self.facing?(ev)
    return false unless ev && $game_player
    delta = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    delta && [$game_player.x + delta[0], $game_player.y + delta[1]] == MACHINE
  end

  def self.team_signature(party)
    return nil unless BlueJohtoEliteSeries.party_identity(party)
    party.map { |mon| [mon.personalID, mon.species, mon.form, mon.level, mon.name] }
  rescue StandardError
    nil
  end

  def self.matches?(row, wanted)
    return false unless row.is_a?(Hash) && row.keys.sort_by(&:to_s) == %w[party region tier] &&
                        row["region"] == "JOHTO" && row["tier"] == wanted["tier"]
    signature = team_signature(row["party"])
    signature && signature == team_signature(wanted["party"])
  end

  AUTO_MULTI_SAVE_MANUAL = [
    "File A".freeze, "File B".freeze, "File C".freeze, "File D".freeze,
    "File E".freeze, "File F".freeze, "File G".freeze, "File H".freeze
  ].freeze

  # Decades Auto Multi Save keeps this label in Player even on an autosave.
  # Inspect only the named candidate's path metadata: no listing, reading,
  # loading or conversion of a save. This is not a slot or adventure proof.
  def self.manual_slot_candidate
    return nil unless defined?(SaveData::MANUAL_SLOTS) && defined?(SaveData::SAVE_DIR) &&
                      SaveData::MANUAL_SLOTS == AUTO_MULTI_SAVE_MANUAL &&
                      SaveData.respond_to?(:get_full_path) && $player && $player.respond_to?(:save_slot)
    player = $player
    label = player.save_slot
    configured = SaveData::SAVE_DIR
    return nil unless label.instance_of?(String) && AUTO_MULTI_SAVE_MANUAL.include?(label) &&
                      configured.instance_of?(String) && !configured.empty?
    label = label.dup.freeze
    configured = configured.dup.freeze
    declared = SaveData.get_full_path(label)
    return nil unless declared.instance_of?(String)
    declared = declared.dup.freeze
    dir = File.expand_path(configured)
    candidate = File.join(dir, "#{label}.rxdata")
    return nil unless File.expand_path(declared) == candidate && File.dirname(candidate) == dir &&
                      File.basename(candidate) == "#{label}.rxdata"
    # Reject visible or aliased directory/file links and hardlinked files.
    parent = File.lstat(dir)
    return nil unless parent.directory? && !parent.symlink? && File.realpath(dir) == dir
    node = File.lstat(candidate)
    return nil unless node.file? && !node.symlink? && node.nlink == 1 && File.realpath(candidate) == candidate
    return nil unless $player.equal?(player) && player.save_slot == label &&
                      SaveData::MANUAL_SLOTS == AUTO_MULTI_SAVE_MANUAL && SaveData::SAVE_DIR == configured &&
                      SaveData.get_full_path(label) == declared
    { "label" => label, "status" => "MANUAL_CANDIDATE_ONLY".freeze }.freeze
  rescue StandardError
    nil
  end

  def self.slot
    # The pinned Continue loader supplies a save hash, not the selected
    # filename. Neither the remembered manual label nor the engine's
    # build magic number proves a unique adventure across loads/saves.
    # Until a real, durable identity is proven, never open/save a slot here.
    nil
  end

  def self.staging_api_ready?(identity)
    return false unless identity && slot == identity && defined?(SaveData) &&
                        SaveData.respond_to?(:save_to_file) && SaveData.respond_to?(:get_data_from_file)
    require "tmpdir"
    require "digest"
    require "digest/sha2"
    true
  rescue LoadError
    false
  end

  def self.read_slot(filename, identity)
    return nil unless identity && slot == identity
    blob = SaveData.get_data_from_file(filename)
    return nil unless blob.is_a?(Hash) && blob[:game_system] && blob[:player] &&
                      blob[:game_system].adventure_magic_number == identity[4] && blob[:player].id == identity[5]
    glob = blob[:global_metadata]
    return nil unless glob && glob.respond_to?(:blue_regions)
    state = glob.blue_regions
    return nil unless state.is_a?(Hash) && state["version"] == 1 &&
                      state["current"] == "JOHTO" && state["johto_pilot"].is_a?(Hash)
    state["johto_pilot"]
  rescue StandardError
    nil
  end

  def self.persist(local, winner, identity, basis)
    # Use the native save codec and same-directory staging; do not delete
    # or truncate the existing save. If replacement isn't supported by
    # the local filesystem, abort and keep the old save.
    return false unless identity && slot == identity
    target = identity[3]
    on_disk = read_slot(target, identity)
    return false unless on_disk && !local.frozen? &&
                        slot == identity && Digest::SHA256.file(target).hexdigest == basis
    if on_disk.key?(KEY)
      return false unless matches?(on_disk[KEY], winner)
      local[KEY] = on_disk[KEY]
      return true
    end
    return false if local.key?(KEY)
    committed = false
    local[KEY] = winner
    begin
      Dir.mktmpdir("johto-hall-", identity[1]) do |temp|
        staged = File.join(temp, identity[2])
        SaveData.save_to_file(staged)
        verified = read_slot(staged, identity)
        return false unless verified && matches?(verified[KEY], winner) &&
                            slot == identity && Digest::SHA256.file(target).hexdigest == basis
        checksum = Digest::SHA256.file(staged).hexdigest
        File.rename(staged, target)
        committed = Digest::SHA256.file(target).hexdigest == checksum &&
                    matches?(read_slot(target, identity)&.fetch(KEY, nil), winner)
      end
    ensure
      local.delete(KEY) unless committed
    end
    committed
  rescue StandardError
    false
  end

  def self.native_scene_ready?
    return false unless defined?(HallOfFame_Scene) && defined?(HallOfFameScreen) && defined?(pbResolveBitmap)
    [:saveHallEntry, :writeTrainerData, :writeWelcome, :pbStartSceneEntry].all? do |m|
      HallOfFame_Scene.instance_methods.include?(m)
    end && pbResolveBitmap("Graphics/UI/Hall of Fame/bars") &&
           pbResolveBitmap("Graphics/UI/Hall of Fame/bg")
  end

  def self.present(party)
    return false unless native_scene_ready?
    clone = BlueJohtoEliteSeries.party_snapshot(party)
    return false unless clone
    scene_type = Class.new(HallOfFame_Scene) do
      define_method(:saveHallEntry) { @hallEntry.replace(clone) } # no global write
      define_method(:writeWelcome) do
        @sprites["overlay"].bitmap.clear
        pbDrawTextPositions(@sprites["overlay"].bitmap,
                            [[_INTL("Hall da Fama de Johto"), Graphics.width / 2, Graphics.height - 68,
                              :center, HallOfFame_Scene::TEXT_BASE_COLOR, HallOfFame_Scene::TEXT_SHADOW_COLOR]])
      end
      define_method(:writeTrainerData) do
        @sprites["msgwindow"] = pbCreateMessageWindow(@viewport)
        pbMessageDisplay(@sprites["msgwindow"], _INTL("Equipe registrada no Hall da Fama de Johto.") + "\\^")
      end
    end
    scene = scene_type.new
    HallOfFameScreen.new(scene).pbStartScreenEntry
    true
  rescue StandardError
    false
  end

  def self.record
    ev = machine
    initial = context
    return false unless initial && facing?(ev) && !@busy && native_scene_ready?
    local, series, party = initial
    candidate = { "region" => "JOHTO", "tier" => series["tier"], "party" => party }
    identity = slot
    unless staging_api_ready?(identity)
      pbMessage(_INTL("O Hall ainda não pode confirmar o arquivo desta aventura. A saída está livre."))
      return false
    end
    @busy = true
    begin
      basis = Digest::SHA256.file(identity[3]).hexdigest
      if local.key?(KEY)
        current = read_slot(identity[3], identity)
        return false unless matches?(local[KEY], candidate) && current && matches?(current[KEY], candidate)
      else
        return false unless pbConfirmMessage(_INTL("Registrar a equipe que venceu Lance e salvar no arquivo desta aventura?"))
        after = context
        return false unless after && after[0].equal?(local) && after[1].equal?(series) &&
                            machine.equal?(ev) && facing?(ev) && slot == identity &&
                            team_signature(after[2]) == team_signature(party)
        unless persist(local, candidate, identity, basis)
          pbMessage(_INTL("O registro não foi confirmado no save. Nenhum prêmio foi ativado."))
          return false
        end
      end
      pbMessage(_INTL("Equipe registrada no Hall da Fama de Johto.")) unless present(party)
      true
    ensure
      @busy = false
    end
  rescue StandardError
    false
  end

  private_class_method :slot, :staging_api_ready?, :read_slot, :persist
end
