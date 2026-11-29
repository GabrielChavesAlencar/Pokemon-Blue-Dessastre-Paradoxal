# Opt-in local outdoor terminals. Native Fly handles animation and transfer.
# No changes to a shared town map, global hooks, existing destinations or saves.
module BlueKalosRoute13Fly
  READY_FILE = "Data/blue-kalos-r13-fly-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_R13_FLY_V1_READY".freeze
  LANDING_KEYS = %w[SHALOUR COUMARINE_ALTA].freeze
  VISITS = "kalos_fly_center_visits".freeze

  def self.flags
    return nil unless defined?(BlueKalosCoumarineGym)
    BlueKalosCoumarineGym.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.route_open?
    !!(flags && defined?(BlueKalosCoumarineGym) && BlueKalosCoumarineGym.plant_open?)
  end

  def self.route_blocked
    return unless flags
    pbMessage(_INTL("A saída para a Rota 13 exige a Insígnia Planta de Ramos."))
  end

  def self.register(key, clinic)
    local = flags
    return false unless local && ready? && LANDING_KEYS.include?(key) && $game_map &&
                        $game_map.map_id == clinic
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

  def self.board(origin, destinations)
    local = flags
    return false unless local && ready? && $game_map && $game_map.map_id == origin &&
                        defined?(HiddenMoveHandlers) && defined?(BlueRegionalPolicy)
    unless route_open? && fly_hm?(local)
      pbMessage(_INTL("Fly exige a Insígnia Planta e a MO entregue por Sycamore em Coumarine."))
      return false
    end
    return false unless $game_temp && $game_temp.fly_destination.nil? && defined?($player) && $player
    pokemon = $player.party.find { |p| p && !p.egg? && !p.fainted? && p.hasMove?(:FLY) }
    unless pokemon
      pbMessage(_INTL("Um Pokémon apto da equipe precisa saber Fly."))
      return false
    end
    return false unless BlueRegionalPolicy.field_result(:FLY, pokemon) == :allowed &&
                        HiddenMoveHandlers.triggerCanUseMove(:FLY, pokemon, true)
    visits = local[VISITS]
    allowed = destinations.select do |key, _name, map_id, x, y|
      LANDING_KEYS.include?(key) && visits.is_a?(Hash) && visits[key] == true &&
        map_id.is_a?(Integer) && map_id != origin && x.is_a?(Integer) && y.is_a?(Integer) &&
        GameData::MapMetadata.try_get(map_id)&.outdoor_map
    end
    if allowed.empty?
      pbMessage(_INTL("Fale com a enfermeira de outro Centro Pokémon de Kalos para registrar um pouso."))
      return false
    end
    index = pbMessage(_INTL("Para onde deseja voar?"), allowed.map { |entry| entry[1] } + [_INTL("Cancelar")], -1)
    return false unless index.is_a?(Integer) && index.between?(0, allowed.length - 1)
    return false unless flags.equal?(local) && $game_map.map_id == origin &&
                        route_open? && fly_hm?(local) && $player.party.include?(pokemon) &&
                        !pokemon.fainted? && pokemon.hasMove?(:FLY) && $game_temp.fly_destination.nil?
    temp = $game_temp
    target = allowed[index].drop(2)
    temp.fly_destination = target
    begin
      HiddenMoveHandlers.triggerUseMove(:FLY, pokemon)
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
