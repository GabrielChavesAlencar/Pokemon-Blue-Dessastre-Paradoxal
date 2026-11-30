module BlueJohtoBlackthornServices
  PREFIX = "JH_J16_BLACKTHORN_SERVICE_".freeze
  STOCK = [:ULTRABALL, :HYPERPOTION, :FULLHEAL, :REVIVE, :MAXREPEL].freeze
  ACTORS = [:NURSE, :PC, :MART].freeze

  def self.register(city, entries, staff)
    return false unless defined?(BlueJohtoBlackthornApproach) && BlueJohtoBlackthornApproach.city_map?(city)
    return false unless entries.is_a?(Array) && entries.size == 2 && staff.is_a?(Array) && staff.size == 3 &&
                        staff.all? { |e| e.is_a?(Integer) && e.positive? } && staff[0] != staff[1]
    return false unless entries.all? { |spec|
      spec.is_a?(Array) && spec.size == 3 && spec[0].is_a?(Integer) && spec[0].positive? &&
        BlueJohtoBlackthornApproach.point?(spec[1]) && spec[2].is_a?(Array) && spec[2].size == 4 &&
        BlueJohtoBlackthornApproach.mid?(spec[2][0]) &&
        BlueJohtoBlackthornApproach.point?(spec[2][1, 2]) && spec[2][3] == 8
    }
    mids = entries.map { |spec| spec[2][0] }
    return false unless mids.uniq.size == 2 && !mids.include?(city) && entries.map(&:first).uniq.size == 2 &&
                        defined?(pbRgssExists?) && mids.all? { |mid| pbRgssExists?(format("Data/Map%03d.rxdata", mid)) }
    proposal = [city, entries.map { |id, pos, goal| [id, pos.dup.freeze, goal.dup.freeze].freeze }.freeze,
                staff.dup.freeze].freeze
    return @binding == proposal if @binding
    @binding = proposal
    true
  end

  def self.active?
    !!(@binding && BlueJohtoBlackthornApproach.arrived?)
  end

  def self.door?(i)
    return false unless $game_map && $game_map.map_id == @binding[0] && $game_player
    id, pos, _ = @binding[1][i]
    actor = $game_map.events[id]
    actor && actor.respond_to?(:name) && actor.name == PREFIX + "DOOR#{i}" &&
      [$game_player.x, $game_player.y] == pos && [actor.x, actor.y] == pos
  end

  def self.enter(i)
    return false unless active? && [0, 1].include?(i) && door?(i) &&
                        defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    goal = @binding[1][i][2]
    reached = false
    pbFadeOutIn do
      next unless active? && door?(i)
      BlueRegionTravel.move_to(goal)
      reached = $game_map && $game_player && [$game_map.map_id, $game_player.x, $game_player.y] == goal.first(3)
    end
    !!reached
  end

  def self.facing?(name)
    return false unless active? && $game_map && $game_player && ACTORS.include?(name)
    index = ACTORS.index(name)
    mid = @binding[1][(name == :MART ? 1 : 0)][2][0]
    return false unless $game_map.map_id == mid
    actor = $game_map.events[@binding[2][index]]
    return false unless actor && actor.respond_to?(:name) && actor.name == PREFIX + name.to_s
    offset = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    offset && [$game_player.x + offset[0], $game_player.y + offset[1]] == [actor.x, actor.y]
  end

  def self.use(name)
    return false unless facing?(name)
    case name
    when :NURSE
      return false unless $player && !$player.party.empty? && defined?(BlueJohtoPilot) &&
                          BlueJohtoPilot.respond_to?(:heal) &&
                          pbConfirmMessage(_INTL("Deseja recuperar sua equipe e registrar este Centro?")) &&
                          facing?(name)
      BlueJohtoPilot.heal
    when :PC
      return false unless defined?(pbPokeCenterPC)
      pbPokeCenterPC
    when :MART
      return false unless defined?(pbPokemonMart) && defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
      return false unless STOCK.all? { |key|
        item = GameData::Item.try_get(key)
        item && item.respond_to?(:price) && item.price.is_a?(Numeric) && item.price.positive? &&
          item.respond_to?(:is_important?) && !item.is_important? &&
          item.respond_to?(:is_machine?) && !item.is_machine?
      }
      pbPokemonMart(STOCK.dup)
    end
    true
  end
end
