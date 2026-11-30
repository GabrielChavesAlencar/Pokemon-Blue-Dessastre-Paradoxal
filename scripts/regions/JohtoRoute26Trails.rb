# Optional J18.2 Route 26 trainer source. No route, transfer or global encounter changes.
module BlueJohtoRoute26Trails
  KEY = "route26_trail_trainers_v1".freeze
  PREFIX = "JH_J18_R26_TRAIL_".freeze
  NPCS = [
    ["Scott", :BLUE_JOHTO_R26_FISHERMAN].freeze,
    ["Vernon", :BLUE_JOHTO_R26_PSYCHIC].freeze,
    ["Joyce", :BLUE_JOHTO_R26_ACE_F].freeze,
    ["Gaven", :BLUE_JOHTO_R26_ACE_M].freeze,
    ["Jake", :BLUE_JOHTO_R26_ACE_M].freeze,
    ["Jamie", :BLUE_JOHTO_R26_ACE_F].freeze
  ].freeze

  def self.register(mid, actors)
    return false unless defined?(BlueJohtoRoute26Approach) && defined?(BlueJohtoTohjoFalls) &&
                        BlueJohtoTohjoFalls.mid?(mid) && defined?(pbRgssExists?) &&
                        pbRgssExists?(format("Data/Map%03d.rxdata", mid)) &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add)
    return false unless actors.is_a?(Array) && actors.size == NPCS.size && actors.all? { |row|
      row.is_a?(Array) && row.size == 2 && row[0].is_a?(Integer) && row[0].positive? &&
        BlueJohtoTohjoFalls.point?(row[1])
    }
    return false unless actors.map(&:first).uniq.size == NPCS.size && actors.map(&:last).uniq.size == NPCS.size
    proposal = [mid, actors.map { |id, position| [id, position.dup.freeze].freeze }.freeze].freeze
    return @binding == proposal if @binding
    @binding = proposal
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_r26_trails,
                      proc { |_scene, _changes| sync })
    EventHandlers.add(:on_step_taken, :blue_johto_r26_trails_arrived,
                      proc { |actor| sync if actor.equal?($game_player) && room? })
    true
  end

  def self.room?
    !!(@binding && $game_map && $game_map.map_id == @binding[0])
  end

  def self.flags
    return nil unless @binding && BlueJohtoRoute26Approach.active?
    local = BlueJohtoRoute26Approach.flags
    entry = BlueJohtoRoute26Approach.receipt(local)
    local if entry && entry["route"] == true
  end

  def self.completed(local)
    return nil unless local.is_a?(Hash)
    return {} unless local.key?(KEY)
    data = local[KEY]
    return nil unless data.is_a?(Hash) && data.all? { |k, v| NPCS.any? { |row| row[0] == k } && v == true }
    data
  end

  def self.actor(i)
    return nil unless room?
    id, pt = @binding[1][i]
    ev = $game_map.events[id]
    ev if ev && ev.respond_to?(:name) && ev.name == PREFIX + NPCS[i][0] && [ev.x, ev.y] == pt
  end

  def self.sync
    return false unless room? && $game_player && $game_self_switches
    actors = NPCS.each_index.map { |i| actor(i) }
    return false unless actors.all?
    visible = !!completed(flags)
    actors.each do |event|
      key = [$game_map.map_id, event.id, "A"]
      prior = !!$game_self_switches[key]
      next if prior == visible
      next if visible && [$game_player.x, $game_player.y] == [event.x, event.y]
      $game_self_switches[key] = visible
      event.refresh if event.respond_to?(:refresh)
    end
    true
  end

  def self.facing?(actor)
    return false unless actor && $game_player
    offset = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    offset && [$game_player.x + offset[0], $game_player.y + offset[1]] == [actor.x, actor.y]
  end

  def self.debug?
    $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
  end

  def self.talk(i)
    return false unless i.is_a?(Integer) && (0...NPCS.size).cover?(i) && !@busy && !debug?
    ev = actor(i)
    return false unless facing?(ev) && $game_self_switches &&
                        $game_self_switches[[$game_map.map_id, ev.id, "A"]] == true
    local = flags
    won = completed(local)
    return false unless won && !local.frozen?
    name, type = NPCS[i]
    if won[name]
      pbMessage(_INTL("{1}: Boa viagem. A casa de repouso e a recepção continuam abertas.", name))
      return true
    end
    return false unless defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
                        GameData::Trainer.exists?(type, name, 0) &&
                        defined?(TrainerBattle) && TrainerBattle.respond_to?(:start) && $player &&
                        $player.party.any? { |mon| mon && mon.respond_to?(:able?) && mon.able? }
    @busy = true
    begin
      return false unless pbConfirmMessage(_INTL("Enfrentar {1} na Rota 26?", name)) && !debug?
      return false unless flags.equal?(local) && completed(local) == won && actor(i).equal?(ev) && facing?(ev)
      return false unless TrainerBattle.start(type, name, 0) == true
      return false unless flags.equal?(local) && completed(local) == won && actor(i).equal?(ev) &&
                          facing?(ev) && !local.frozen?
      local[KEY] = won.merge(name => true)
      pbMessage(_INTL("{1}: Obrigado pelo desafio.", name))
      true
    ensure
      @busy = false
    end
  end
end
