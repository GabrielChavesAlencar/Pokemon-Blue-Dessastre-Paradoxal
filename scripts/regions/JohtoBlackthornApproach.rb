# J16.3. Never treats prior preview flags as physical arrival evidence.
module BlueJohtoBlackthornApproach
  PREFIX = "JH_J16_BLACKTHORN_GO".freeze
  KEY = "blackthorn_approach_authored_v1".freeze
  STEPS = ["ice_east", "city", "route45", "route46", "dark_cave"].freeze
  REQUIRES = [nil, "ice_east", "city", "route45", "route45"].freeze

  def self.point?(value)
    value.is_a?(Array) && value.size == 2 && value.all? { |n| n.is_a?(Integer) && n >= 0 }
  end

  def self.mid?(id)
    id.is_a?(Integer) && (1..999).cover?(id) && !(600..699).cover?(id)
  end

  def self.register(links)
    return false unless links.is_a?(Array) && [2, 4, 5].include?(links.size) && links.all? { |link|
      link.is_a?(Array) && link.size == 4 && mid?(link[0]) && link[1].is_a?(Integer) && link[1].positive? &&
        point?(link[2]) && link[3].is_a?(Array) && link[3].size == 4 &&
        mid?(link[3][0]) && point?(link[3][1, 2]) && [2, 4, 6, 8].include?(link[3][3])
    }
    mids = [links[0][0], *links.map { |link| link[3][0] }]
    next_map = [mids[0], mids[1], mids[2], mids[3], mids[3]].first(links.size)
    return false unless mids.uniq.size == mids.size && links.map(&:first) == next_map &&
                        defined?(BlueJohtoIceDepths) && defined?(BlueJohtoBlackthorn) &&
                        defined?(pbRgssExists?) && mids.all? { |id| pbRgssExists?(format("Data/Map%03d.rxdata", id)) }
    binding = links.map { |a, b, c, d| [a, b, c.dup.freeze, d.dup.freeze].freeze }.freeze
    return @binding == binding if @binding
    @binding = binding
    true
  end

  def self.active?
    !!(@binding && BlueJohtoIceDepths.depths_completed?)
  end

  def self.read(flags)
    return nil unless flags.is_a?(Hash)
    return {} unless flags.key?(KEY)
    data = flags[KEY]
    return nil unless data.is_a?(Hash) && data.all? { |key, val| STEPS.first(@binding.size).include?(key) && val == true }
    return nil unless data.keys.all? { |key| req = REQUIRES[STEPS.index(key)]; req.nil? || data[req] == true }
    data
  end

  def self.arrived?
    return false unless active?
    data = read(BlueJohtoBlackthorn.progress)
    !!(data && data["city"])
  end

  def self.city_map?(map_id)
    !!(@binding && @binding[1][3][0] == map_id)
  end

  def self.actor?(index)
    place, id, at, _ = @binding[index]
    return false unless $game_map && $game_map.map_id == place && $game_player &&
                        [$game_player.x, $game_player.y] == at
    actor = $game_map.events[id]
    actor && actor.respond_to?(:name) && actor.name == PREFIX + index.to_s && [actor.x, actor.y] == at
  end

  def self.enter(index)
    return false unless active? && index.is_a?(Integer) && index >= 0 && index < @binding.size &&
                        !@transferring && actor?(index)
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    flags = BlueJohtoBlackthorn.progress
    data = read(flags)
    req = REQUIRES[index]
    return false unless data && !flags.frozen? && (req.nil? || data[req]) &&
                        defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    goal = @binding[index][3]
    reached = false
    @transferring = true
    begin
      pbFadeOutIn do
        next unless active? && actor?(index) && flags.equal?(BlueJohtoBlackthorn.progress)
        BlueRegionTravel.move_to(goal)
        next unless active? && $game_map && $game_player &&
                    [$game_map.map_id, $game_player.x, $game_player.y, $game_player.direction] == goal &&
                    flags.equal?(BlueJohtoBlackthorn.progress)
        after = read(flags)
        next unless after && !flags.frozen? && (req.nil? || after[req])
        flags[KEY] = after.merge(STEPS[index] => true) unless after[STEPS[index]]
        reached = true
      end
    ensure
      @transferring = false
    end
    reached
  end
end
