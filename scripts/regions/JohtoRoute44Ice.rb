# J16.1: genuine Tower → Mahogany → Route 44 → Ice Path western mouth.
# New authored receipt only; there are no preview readiness files or changes
# to the legacy JohtoBlackthorn handlers. Reverse exits are native map events.
module BlueJohtoRoute44Ice
  MAHOGANY = 608
  KEY = "route44_ice_approach_authored_v1".freeze
  NAMES = ["JH_J16_R44_TOWN_GATE", "JH_J16_R44_ICE_MOUTH"].freeze
  STEPS = ["r44", "ice_west"].freeze

  def self.point?(value)
    value.is_a?(Array) && value.size == 2 && value.all? { |n| n.is_a?(Integer) && n >= 0 }
  end

  def self.authored_map?(mid)
    mid.is_a?(Integer) && (1..999).cover?(mid) && !(600..699).cover?(mid)
  end

  def self.register(links)
    return false unless links.is_a?(Array) && links.size == 2 && links.all? { |link|
      link.is_a?(Array) && link.size == 4 && link[1].is_a?(Integer) && link[1].positive? &&
        point?(link[2]) && link[3].is_a?(Array) && link[3].size == 4 &&
        authored_map?(link[3][0]) && point?(link[3][1, 2]) && [2, 4, 6, 8].include?(link[3][3])
    }
    route, ice = links[0][3][0], links[1][3][0]
    return false unless route != ice && links[0][0] == MAHOGANY && links[1][0] == route &&
                        links[1][2] != links[0][3][1, 2] &&
                        defined?(BlueJohtoBlackthorn) && defined?(BlueJohtoRadioFinale) &&
                        defined?(pbRgssExists?) &&
                        [MAHOGANY, route, ice].all? { |mid| pbRgssExists?(format("Data/Map%03d.rxdata", mid)) }
    proposal = links.map { |origin, event, xy, goal| [origin, event, xy.dup.freeze, goal.dup.freeze].freeze }.freeze
    return @binding == proposal if @binding
    @binding = proposal
    true
  end

  def self.active?
    !!(@binding && BlueJohtoRadioFinale.restored? && BlueJohtoBlackthorn.seven_badges?)
  end

  def self.receipt(flags)
    return nil unless flags.is_a?(Hash)
    return {} unless flags.key?(KEY)
    entry = flags[KEY]
    return nil unless entry.is_a?(Hash) && entry.size <= STEPS.size &&
                      entry.all? { |k, value| STEPS.include?(k) && value == true }
    return nil if entry["ice_west"] && !entry["r44"]
    entry
  end

  def self.route_reached?
    return false unless active?
    data = receipt(BlueJohtoBlackthorn.progress)
    !!(data && data["r44"])
  end

  def self.ice_mouth_reached?
    return false unless active?
    data = receipt(BlueJohtoBlackthorn.progress)
    !!(data && data["ice_west"])
  end

  def self.actor?(link, index)
    return false unless $game_player && $game_map && $game_map.map_id == link[0]
    return false unless [$game_player.x, $game_player.y] == link[2]
    event = $game_map.events[link[1]]
    event && event.respond_to?(:name) && event.name == NAMES[index] && [event.x, event.y] == link[2]
  end

  def self.arrived?(goal)
    $game_map && $game_player &&
      [$game_map.map_id, $game_player.x, $game_player.y, $game_player.direction] == goal
  end

  def self.enter(index)
    return false unless @binding && index.is_a?(Integer) && (0..1).cover?(index) && !@in_flight
    link = @binding[index]
    return false unless actor?(link, index)
    unless active?
      pbMessage(_INTL("A passagem de Mahogany só abre após restaurar a Rádio e obter as sete insígnias de Johto.")) if index == 0
      return false
    end
    return false unless index == 0 || route_reached?
    flags = BlueJohtoBlackthorn.progress
    data = receipt(flags)
    return false unless data && !flags.frozen? && defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    goal = link[3]
    reached = false
    @in_flight = true
    begin
      pbFadeOutIn do
        next unless active? && actor?(link, index) && flags.equal?(BlueJohtoBlackthorn.progress)
        BlueRegionTravel.move_to(goal)
        next unless arrived?(goal) && active? && flags.equal?(BlueJohtoBlackthorn.progress)
        now = receipt(flags)
        next unless now && !flags.frozen? && (index == 0 || now["r44"])
        flags[KEY] = now.merge(STEPS[index] => true) unless now[STEPS[index]]
        reached = true
      end
    ensure
      @in_flight = false
    end
    reached
  end
end
