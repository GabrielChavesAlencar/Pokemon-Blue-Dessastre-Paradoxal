# Kalos-only Fly. Bindings and a separate policy marker are required to opt in.
module BlueKalosRoute13Fly
  READY_FILE = "Data/blue-kalos-r13-fly-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_R13_FLY_V1_READY".freeze
  POLICY_FILE = "Data/blue-kalos-fly-policy-ready.txt".freeze
  POLICY_VALUE = "BLUE_KALOS_FLY_POLICY_V1_READY".freeze
  LANDING_KEYS = %w[SHALOUR COUMARINE_ALTA].freeze
  MAPID_LAB_LANDINGS = {
    "SHALOUR" => [5140, 26, 7].freeze,
    "COUMARINE_ALTA" => [5037, 23, 9].freeze
  }.freeze
  MAPID_LAB_CLINICS = {
    "SHALOUR" => [5034, 1401, "KALOS_SHALOUR_NURSE", 7, 4].freeze,
    "COUMARINE_ALTA" => [5038, 2001, "KALOS_COUMARINE_NURSE", 7, 4].freeze
  }.freeze
  VISITS = "kalos_fly_center_visits".freeze

  def self.flags
    return nil unless defined?(BlueKalosCoumarineGym)
    BlueKalosCoumarineGym.flags
  end

  def self.marker?(path, expected)
    File.file?(path) && !File.symlink?(path) && File.read(path).strip == expected
  rescue IOError, SystemCallError
    false
  end

  def self.ready?
    marker?(READY_FILE, READY_VALUE)
  end

  def self.policy_enabled?
    return false unless ready? && marker?(POLICY_FILE, POLICY_VALUE) &&
                        defined?(BlueKalosFlyBindings::LANDINGS)
    rows = BlueKalosFlyBindings::LANDINGS
    return false unless rows.is_a?(Array)
    valid = rows.all? do |entry|
      entry.is_a?(Array) && entry.length == 5 && entry[1].is_a?(String) &&
        entry[2].is_a?(Integer) &&
        entry[3..4].all? { |value| value.is_a?(Integer) && value >= 0 }
    end
    return false unless valid && rows.map { |entry| entry[0] } == LANDING_KEYS &&
                        rows.map { |entry| entry[2] }.uniq.size == LANDING_KEYS.size
    # Never mix legacy aliases with the fixed MapID Lab layout, or infer
    # an endpoint merely because its ID is within the larger Kalos block.
    rows.all? { |entry| entry[2].between?(1, 999) } ||
      rows.all? { |entry| MAPID_LAB_LANDINGS[entry[0]] == entry.drop(2) }
  end

  def self.route_open?
    !!(flags && defined?(BlueKalosCoumarineGym) && BlueKalosCoumarineGym.plant_open?)
  end

  def self.route_blocked
    return unless flags
    pbMessage(_INTL("A saída para a Rota 13 exige a Insígnia Planta de Ramos."))
  end

  def self.clinic_contact?(key, clinic)
    return true if clinic.is_a?(Integer) && clinic.between?(1, 999)
    spec = MAPID_LAB_CLINICS[key]
    return false unless spec && clinic == spec[0] && $game_map.respond_to?(:events) &&
                        $game_player && $game_player.respond_to?(:pbFacingEvent)
    _, id, name, x, y = spec
    events = $game_map.events
    event = events[id] if events.is_a?(Hash)
    !!(event && event.id == id && event.map_id == clinic && event.name == name &&
       [event.x, event.y] == [x, y] && $game_player.pbFacingEvent(true).equal?(event))
  end

  def self.register(key, clinic)
    local = flags
    return false unless local && ready? && LANDING_KEYS.include?(key) && $game_map &&
                        $game_map.map_id == clinic && clinic_contact?(key, clinic)
    visited = local[VISITS]
    return false unless visited.nil? || visited.is_a?(Hash)
    local[VISITS] ||= {}
    local[VISITS][key] = true
    true
  end

  def self.fly_hm?(local)
    return false unless defined?(BlueKalosCoumarineRail) && defined?($bag) && $bag
    claimed = local[BlueKalosCoumarineRail::FLY_KEY]
    BlueKalosCoumarineRail::FLY_HMS.any? do |id|
      id.to_s == claimed && BlueKalosCoumarineRail.fly_item?(id) && $bag.has?(id)
    end
  end

  def self.pokemon(selected = nil)
    return nil unless defined?($player) && $player
    able = proc { |mon| mon && !mon.egg? && !mon.fainted? && mon.hasMove?(:FLY) }
    if selected
      return $player.party.any? { |mon| mon.equal?(selected) } && able.call(selected) ? selected : nil
    end
    $player.party.find(&able)
  end

  def self.field_result(selected = nil)
    return :unavailable unless policy_enabled?
    local = flags
    return :unavailable unless local
    return :badge unless route_open?
    return :hm unless fly_hm?(local)
    return :pokemon unless pokemon(selected)
    :allowed
  end

  def self.destinations
    return [] unless policy_enabled? && $game_map
    local = flags
    visited = local && local[VISITS]
    return [] unless visited.is_a?(Hash)
    origin = $game_map.map_id
    BlueKalosFlyBindings::LANDINGS.select do |key, _name, map_id, x, y|
      LANDING_KEYS.include?(key) && visited[key] == true &&
        map_id.is_a?(Integer) && map_id != origin && x.is_a?(Integer) && y.is_a?(Integer) &&
        GameData::MapMetadata.try_get(map_id)&.outdoor_map
    end
  end

  def self.destination_allowed?(target)
    target.is_a?(Array) && target.length == 3 && target.all? { |value| value.is_a?(Integer) } &&
      destinations.any? { |entry| entry.drop(2) == target }
  end

  def self.choose_destination
    return nil unless pbCanFly?
    allowed = destinations
    return nil if allowed.empty?
    index = pbMessage(_INTL("Para onde deseja voar?"), allowed.map { |entry| entry[1] } + [_INTL("Cancelar")], -1)
    return nil unless index.is_a?(Integer) && index.between?(0, allowed.length - 1)
    target = allowed[index].drop(2)
    pbCanFly? && destination_allowed?(target) ? target : nil
  end

  # Old program-only event drafts may still pass an embedded list. Only the
  # central approved binding is trusted once the new policy is mounted.
  def self.board(origin, _old_destinations = nil)
    return false unless flags && $game_map && $game_map.map_id == origin &&
                        defined?(HiddenMoveHandlers) && defined?(BlueRegionalPolicy) &&
                        BlueRegionalPolicy.kalos_fly_context?
    flyer = pokemon
    return false unless pbCanFly?(flyer, true)
    return false unless $game_temp && $game_temp.fly_destination.nil?
    target = choose_destination
    return false unless target
    temp = $game_temp
    temp.fly_destination = target
    begin
      HiddenMoveHandlers.triggerUseMove(:FLY, flyer)
      $game_map.map_id == target[0]
    ensure
      temp.fly_destination = nil if temp.fly_destination.equal?(target)
    end
  end

  def self.trail_sign
    return unless flags
    pbMessage(_INTL("Terras Áridas. O caminho para a usina continua fechado; Coumarine fica ao norte."))
  end

  def self.burn_heal
    local = flags
    return false unless local && ready? && route_open? && local["r13_north_burn_heal"] != true
    return false unless GameData::Item.try_get(:BURNHEAL) && pbReceiveItem(:BURNHEAL)
    local["r13_north_burn_heal"] = true
    true
  end
end
