# Dark Cave mouths only. Never joins its two sectors or changes campaign state.
module BlueJohtoDarkCave
  PREFIX = "JH_J19_DARK_CAVE_GO".freeze

  def self.point?(value)
    value.is_a?(Array) && value.size == 2 && value.all? { |n| n.is_a?(Integer) && n >= 0 }
  end

  def self.register(links)
    return false unless links.is_a?(Array) && [1, 2].include?(links.size) && links.all? { |row|
      row.is_a?(Array) && row.size == 4 && row[0].is_a?(Integer) && (1..999).cover?(row[0]) &&
        row[1].is_a?(Integer) && row[1].positive? && point?(row[2]) && row[3].is_a?(Array) &&
        row[3].size == 4 && row[3][0] == 628 && point?(row[3][1, 2]) && [2, 4, 6, 8].include?(row[3][3])
    } && links.first[0] == 627
    if links.size == 2
      return false unless defined?(BlueJohtoBlackthornApproach) &&
                          BlueJohtoBlackthornApproach.route46_map?(links.last[0])
    end
    return false unless defined?(BlueJohtoPilot) && defined?(pbRgssExists?) &&
                        ([628] + links.map(&:first)).all? { |id| pbRgssExists?(format("Data/Map%03d.rxdata", id)) }
    plan = links.map { |a, b, c, d| [a, b, c.dup.freeze, d.dup.freeze].freeze }.freeze
    return @binding == plan if @binding
    @binding = plan
    true
  end

  def self.context(i)
    state = BlueJohtoPilot.regional_state
    return nil unless state && state["johto_pilot"].is_a?(Hash)
    return state if i == 0
    return nil unless defined?(BlueJohtoBlackthornApproach) && BlueJohtoBlackthornApproach.arrived? &&
                      BlueJohtoBlackthornApproach.route46_map?(@binding[i][0])
    path = BlueJohtoBlackthornApproach.read(state["johto_pilot"])
    state if path && path["route45"] && path["route46"]
  end

  def self.touch?(i)
    origin, id, at, _ = @binding[i]
    return false unless $game_map && $game_map.map_id == origin && $game_player &&
                        [$game_player.x, $game_player.y] == at
    event = $game_map.events[id]
    event && event.respond_to?(:name) && event.name == PREFIX + i.to_s && [event.x, event.y] == at
  end

  def self.enter(i)
    return false unless @binding && i.is_a?(Integer) && i >= 0 && i < @binding.size && !@moving &&
                        touch?(i) && defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    state = context(i)
    return false unless state
    goal = @binding[i][3]
    reached = false
    @moving = true
    begin
      pbFadeOutIn do
        next unless context(i).equal?(state) && touch?(i)
        BlueRegionTravel.move_to(goal)
        reached = context(i).equal?(state) && $game_map && $game_player &&
                  [$game_map.map_id, $game_player.x, $game_player.y, $game_player.direction] == goal
      end
    ensure
      @moving = false
    end
    !!reached
  end
end
