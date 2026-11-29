# Native coast receipts + local Fly. Inert unless a future installer explicitly
# supplies reviewed bindings; no transfer, medicine consumption or healing here.
module BlueJohtoCoastalReturn
  OLIVINE = 606
  CIANWOOD = 607
  R39 = 640
  R40 = 641
  R41 = 643
  CITIES = [OLIVINE, CIANWOOD].freeze
  WHIRL_ROOMS = [644, 645, 646, 647].freeze
  HM_ALIASES = [:HM02, :HMFLY].freeze
  SAVE_KEY = "johto_coast_return_v1".freeze
  BAGS = ["arrived_olivine", "arrived_cianwood", "arrived_route41", "hm_ready", "physical_return", "fly_return"].freeze
  STEPS = ["out40", "out41", "back41", "back40"].freeze
  PAIRS = [[R39, OLIVINE], [OLIVINE, R40], [R40, OLIVINE], [R40, R41],
           [R41, R40], [R41, CIANWOOD], [CIANWOOD, R41]].map(&:freeze).freeze

  module TownMapRestriction
    def each_fly_point
      return enum_for(:each_fly_point) unless block_given?
      return super unless BlueJohtoCoastalReturn.scope?
      super do |point|
        yield point if BlueJohtoCoastalReturn.allowed_destination?(point[:fly_spot])
      end
    end
  end

  def self.hm_data(id)
    return nil unless HM_ALIASES.include?(id) && defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    item = GameData::Item.try_get(id)
    return nil unless item && item.respond_to?(:is_HM?) && item.is_HM? &&
                      item.respond_to?(:move) && item.move == :FLY
    item
  end

  def self.native_town_spots
    result = []
    return result unless defined?(GameData::TownMap) && GameData::TownMap.respond_to?(:each)
    GameData::TownMap.each do |town|
      next unless town.respond_to?(:points)
      town.points.each { |point| result << point[:fly_spot] if point[:fly_spot].is_a?(Array) }
    end
    result
  end

  def self.register(hm, landings, seams)
    hm = hm.to_sym if hm.is_a?(String) && ["HM02", "HMFLY"].include?(hm)
    return false unless hm_data(hm) && defined?(pbRgssExists?) && defined?(EventHandlers) &&
                        EventHandlers.respond_to?(:add)
    return false unless defined?(BlueJohtoCianwoodPharmacy) && defined?(BlueJohtoChuckGym) &&
                        defined?(BlueRegionalPolicy) && BlueRegionalPolicy.respond_to?(:johto_coast_surf_configured?) &&
                        BlueRegionalPolicy.johto_coast_surf_configured?
    return false unless [OLIVINE, CIANWOOD, R39, R40, R41].all? { |id| pbRgssExists?(format("Data/Map%03d.rxdata", id)) }
    return false unless landings.is_a?(Hash) && landings.keys.sort == CITIES.sort && seams.is_a?(Array)
    points = native_town_spots
    destinations = {}
    landings.each do |city, tuple|
      return false unless tuple.is_a?(Array) && tuple.length == 3 &&
                          tuple.all? { |n| n.is_a?(Integer) && n >= 0 } &&
                          tuple.first == city && points.count(tuple) == 1
      destinations[city] = tuple.dup.freeze
    end
    arrival = {}
    seams.each do |row|
      return false unless row.is_a?(Array) && row.length == 3
      a, b, positions = row
      pair = [a, b].freeze
      return false unless PAIRS.include?(pair) && !arrival.key?(pair) && positions.is_a?(Array) && !positions.empty?
      entries = []
      positions.each do |position|
        return false unless position.is_a?(Array) && position.size == 4
        x, y, direction, wet = position
        return false unless x.is_a?(Integer) && y.is_a?(Integer) && x >= 0 && y >= 0 &&
                            [2, 4, 6, 8].include?(direction) && [true, false].include?(wet)
        return false if ((a == R40 && b == R41) || (a == R41 && b == R40)) && !wet
        return false if a == R39 && wet
        entries << position.dup.freeze
      end
      return false unless entries.size == entries.uniq.size
      arrival[pair] = entries.freeze
    end
    return false unless arrival.keys.sort == PAIRS.sort
    proposed = [hm, destinations.freeze, arrival.freeze].freeze
    return @binding == proposed if @binding
    @binding = proposed
    EventHandlers.add(:on_enter_map, :blue_johto_native_coast_receipt,
                      proc { |old_map| observe(old_map) })
    if defined?(UI::TownMapVisuals) && UI::TownMapVisuals.method_defined?(:each_fly_point)
      UI::TownMapVisuals.prepend(TownMapRestriction)
    end
    true
  end

  def self.configured?
    !!@binding
  end

  def self.route41_native_arrival?
    flags = receipt
    !!(flags && flags["arrived_route41"])
  end

  def self.observe_whirl_transition(old_map, current)
    return false unless WHIRL_ROOMS.include?(old_map) || WHIRL_ROOMS.include?(current)
    # An inland warp, reload or unverified exit must not clear the journey.
    true
  end

  def self.clear_whirl_checkpoint_after_safe_exit
    return false unless defined?(BlueJohtoWhirlIslandGuard) &&
                        BlueJohtoWhirlIslandGuard.verified_exit_in_progress?
    flags = receipt
    return false unless flags
    flags.delete("step")
    true
  end

  def self.scope?
    !!(@binding && defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state)
  end

  def self.receipt(make = false)
    return nil unless scope?
    flags = BlueJohtoPilot.progress
    return nil unless flags.is_a?(Hash)
    return (make ? (flags[SAVE_KEY] = {}) : {}) unless flags.key?(SAVE_KEY)
    record = flags[SAVE_KEY]
    return nil unless record.is_a?(Hash)
    return nil unless record.all? { |key, value| BAGS.include?(key) ? value == true : key == "step" && STEPS.include?(value) }
    record
  end

  def self.physical_returned?
    flags = receipt
    !!(flags && flags["physical_return"])
  end

  def self.fly_returned?
    flags = receipt
    !!(flags && flags["fly_return"])
  end

  def self.valid_seam?(old_map, map)
    here = @binding[2][[old_map, map]]
    return false unless here && $game_player && $PokemonGlobal && $PokemonGlobal.respond_to?(:surfing)
    here.include?([$game_player.x, $game_player.y, $game_player.direction, !!$PokemonGlobal.surfing])
  end

  def self.observe(old_map)
    return unless scope? && $game_map && old_map.is_a?(Integer) && old_map.positive?
    current = $game_map.map_id
    return if old_map == current
    BlueJohtoWhirlIslandGuard.note_coastal_exit(old_map, current) if defined?(BlueJohtoWhirlIslandGuard)
    return if defined?(BlueJohtoWhirlIslandGuard) && BlueJohtoWhirlIslandGuard.defer_coast_cleanup?(old_map)
    return if observe_whirl_transition(old_map, current)
    flags = receipt
    return unless flags
    if !valid_seam?(old_map, current)
      flags.delete("step")
      return
    end
    flags = receipt(true)
    return unless flags
    before = flags.delete("step")
    case [old_map, current]
    when [R39, OLIVINE]
      flags["arrived_olivine"] = true
    when [OLIVINE, R40]
      flags["step"] = "out40" if flags["arrived_olivine"]
    when [R40, R41]
      # This branch executes only after the exact native seam and Surf
      # observation. Never infer it from old route41_visited or save data.
      flags["arrived_route41"] = true
      flags["step"] = "out41" if before == "out40"
    when [R41, CIANWOOD]
      flags["arrived_cianwood"] = true if before == "out41"
    when [CIANWOOD, R41]
      flags["arrived_route41"] = true
      if flags["arrived_cianwood"] && BlueJohtoCianwoodPharmacy.carries_prescription?
        flags["step"] = "back41"
      end
    when [R41, R40]
      flags["step"] = "back40" if before == "back41"
    when [R40, OLIVINE]
      if before == "back40" && BlueJohtoCianwoodPharmacy.carries_prescription?
        flags["physical_return"] = true
        BlueJohtoPilot.progress["olivine_returned_with_medicine"] = true
      end
    end
  end

  def self.discovered?(city)
    flags = receipt
    key = {OLIVINE => "arrived_olivine", CIANWOOD => "arrived_cianwood"}[city]
    !!(flags && key && flags[key] && $PokemonGlobal && $PokemonGlobal.respond_to?(:visitedMaps) &&
       $PokemonGlobal.visitedMaps && $PokemonGlobal.visitedMaps[city])
  end

  def self.local_storm?
    state = BlueJohtoPilot.regional_state
    state && defined?(BlueRegions) && BlueRegions.local_achievements(state, "JOHTO").include?("STORM")
  end

  def self.reward(map)
    return false unless scope? && $game_map && $game_map.map_id == CIANWOOD && map == CIANWOOD
    flags = receipt
    return false unless flags && discovered?(CIANWOOD)
    unless local_storm?
      pbMessage(_INTL("Depois de vencer Chuck, volte aqui para habilitar Fly em Johto."))
      return false
    end
    hm = @binding[0]
    return false unless hm_data(hm) && $bag && $bag.respond_to?(:has?)
    if flags["hm_ready"]
      pbMessage(_INTL("Fly em Johto só pousa nos destinos costeiros que você visitou."))
      return true
    end
    return false unless pbConfirmMessage(_INTL("Habilitar Fly em Johto para as cidades costeiras já visitadas?"))
    return false unless local_storm? && discovered?(CIANWOOD) && hm_data(hm) && $bag && $bag.respond_to?(:has?)
    flags = receipt(true)
    return false unless flags && !flags["hm_ready"]
    # Adopt the same legitimate, already carried native HM without adding
    # a second copy; this still requires Storm and this actual local NPC.
    unless $bag.has?(hm) || (pbReceiveItem(hm, 1) == true && $bag.has?(hm))
      pbMessage(_INTL("Guardei a HM para quando houver espaço na Bolsa."))
      return false
    end
    flags["hm_ready"] = true
    BlueJohtoPilot.progress["cianwood_fly_rewarded"] = true
    true
  end

  def self.eligible_fly_pokemon(requested = nil)
    return nil unless $player && $player.respond_to?(:party)
    $player.party.find do |member|
      member && (!requested || member.equal?(requested)) && member.respond_to?(:able?) && member.able? &&
        member.respond_to?(:hasMove?) && member.hasMove?(:FLY)
    end
  end

  def self.field_result(pokemon = nil)
    return :unavailable unless scope? && $game_map && CITIES.include?($game_map.map_id) &&
                               discovered?($game_map.map_id)
    return :badge unless local_storm?
    state = BlueJohtoPilot.regional_state
    flags = receipt
    return :event unless flags && flags["hm_ready"]
    hm = @binding[0]
    return :hm unless hm_data(hm) && $bag && $bag.respond_to?(:has?) && $bag.has?(hm)
    result = BlueRegions.field_access(state, "JOHTO", "FLY", true)
    return result unless result == :allowed
    return :pokemon unless eligible_fly_pokemon(pokemon)
    :allowed
  end

  def self.allowed_destination?(destination)
    return false unless scope? && $game_map && destination.is_a?(Array) && destination.length == 3
    city = destination.first
    field_result == :allowed && city != $game_map.map_id && discovered?(city) && @binding[1][city] == destination &&
      native_town_spots.include?(destination)
  end

  def self.finish_fly(origin, destination)
    return unless scope? && origin == CIANWOOD && destination && destination.first == OLIVINE &&
                  $game_map && $game_map.map_id == OLIVINE && $game_player &&
                  [$game_player.x, $game_player.y] == destination[1, 2] &&
                  BlueJohtoCianwoodPharmacy.carries_prescription?
    flags = receipt(true)
    return unless flags
    flags["fly_return"] = true
    BlueJohtoPilot.progress["olivine_returned_with_medicine"] = true
  end
end
