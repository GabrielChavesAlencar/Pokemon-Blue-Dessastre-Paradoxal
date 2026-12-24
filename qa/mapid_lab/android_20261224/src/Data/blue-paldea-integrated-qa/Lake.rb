# frozen_string_literal: true
# Android detached candidate: the two authored mount-launch interpreter calls
# are a ride action, not a local HM or a generic Surf unlock.
module PaldeaAndroidCasseroyaRide
  MAP_ID = 8036
  BANKS = {
    8 => [:coast_launch, 51, 46].freeze,
    9 => [:island_launch, 40, 33].freeze
  }.freeze
  SCOPE = :paldea_android_casseroya_bank_action

  def self.preflight?(approved_copy:)
    return false unless approved_copy.equal?(true) && defined?(PaldeaAndroidPrivateCampaign) &&
      PaldeaIntegrated.approved?(MAP_ID) && defined?(PaldeaLegendsTrail) &&
      PaldeaLegendsTrail.respond_to?(:swim) && PaldeaLegendsTrail.respond_to?(:owner?) &&
      PaldeaLegendsTrail.respond_to?(:swim_receipt?) && defined?(BlueRegionalPolicy) &&
      BlueRegionalPolicy.respond_to?(:state) && BlueRegionalPolicy.respond_to?(:field_result) &&
      BlueRegionalPolicy.respond_to?(:field_allowed?) && !defined?(MapIDCasseroyaRide)
    Object.private_method_defined?(:pbMapInterpreter) &&
      (Object.private_method_defined?(:pbStartSurfing) || Object.method_defined?(:pbStartSurfing))
  end

  def self.install!(approved_copy:)
    return false unless preflight?(approved_copy: approved_copy)
    legends = PaldeaLegendsTrail.singleton_class
    policy = BlueRegionalPolicy.singleton_class
    legends.prepend(Event) unless legends.ancestors.include?(Event)
    policy.prepend(Field) unless policy.ancestors.include?(Field)
    Object.prepend(Launch) unless Object.ancestors.include?(Launch)
    true
  end

  def self.owned_lake?
    defined?(PaldeaAndroidPrivateCampaign) && PaldeaIntegrated.approved?(MAP_ID) &&
      $game_map && $game_map.map_id == MAP_ID
  end

  def self.ready?
    token = Thread.current[SCOPE]
    return false unless token && owned_lake?
    id, actor, kind, x, y = token
    hero, map, temp, global = $game_player, $game_map, $game_temp, $PokemonGlobal
    return false unless actor && BANKS[id] == [kind, x, y] && hero && temp && global &&
      $map_factory && !temp.in_battle && !temp.player_transferring && !global.surfing &&
      !hero.moving? && !hero.jumping? && BlueRegionalPolicy.state&.fetch("current", nil) == "PALDEA"
    interpreter = pbMapInterpreter
    return false unless interpreter && interpreter.running? && interpreter.get_character(0).equal?(actor)
    PaldeaLegendsTrail.owner?(:dragon, kind, map, actor, id, hero) &&
      PaldeaLegendsTrail.swim_receipt?(global) &&
      $map_factory.getFacingCoords(hero.x, hero.y, hero.direction) == [x, y] &&
      map.data[x, y, 0] == 386 && hero.pbFacingTerrainTag.can_surf_freely &&
      hero.can_ride_vehicle_with_follower? && !map.metadata&.always_bicycle
  rescue StandardError
    false
  end

  def self.with_bank(id, actor, kind, x, y)
    return false if Thread.current[SCOPE] || !owned_lake? || BANKS[id] != [kind, x, y]
    global = $PokemonGlobal
    Thread.current[SCOPE] = [id, actor, kind, x, y].freeze
    begin
      # An incomplete owned event still runs its original "not yet" dialogue.
      # The engine and the field result both independently check the scope.
      completed = yield
      !!(completed && global && $PokemonGlobal.equal?(global) && global.surfing)
    ensure
      Thread.current[SCOPE] = nil
    end
  end

  module Event
    def swim(id, actor, kind, x, y)
      PaldeaAndroidCasseroyaRide.with_bank(id, actor, kind, x, y) { super }
    end
  end

  module Launch
    private

    def pbStartSurfing(*args, &block)
      return false if PaldeaAndroidCasseroyaRide.owned_lake? && !PaldeaAndroidCasseroyaRide.ready?
      super
    end
  end

  module Field
    def field_result(move, selected = nil)
      result = super
      return result unless move == :SURF && selected.nil? && [:event, :hm].include?(result)
      PaldeaAndroidCasseroyaRide.ready? ? :allowed : result
    end
  end
end
