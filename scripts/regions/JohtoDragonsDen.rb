# Native Dragon's Den proof and unique Rising/Dragon Pulse handoff.
module BlueJohtoDragonsDen
  KEY = "blackthorn_dragons_den_authored_v1".freeze
  PREFIX = "JH_J16_DRAGONS_DEN_".freeze
  ORDER = %w[foyer lake whirl shrine trial rising tm].freeze
  GATE_RECEIPTS = %w[foyer lake shrine].freeze

  def self.register(gates, actors, whirlpool_hm, tm)
    return false unless defined?(BlueJohtoBlackthornApproach) && defined?(BlueJohtoClairGym) &&
                        defined?(BlueJohtoBlackthorn) && defined?(BlueJohtoWhirlpoolField)
    return false unless gates.is_a?(Array) && gates.size == 3 && gates.all? { |a|
      a.is_a?(Array) && a.size == 4 && BlueJohtoBlackthornApproach.mid?(a[0]) &&
        a[1].is_a?(Integer) && a[1].positive? && BlueJohtoBlackthornApproach.point?(a[2]) &&
        a[3].is_a?(Array) && a[3].size == 4 && BlueJohtoBlackthornApproach.mid?(a[3][0]) &&
        BlueJohtoBlackthornApproach.point?(a[3][1, 2]) && a[3][3] == 8
    }
    rooms = [gates[0][0], *gates.map { |row| row[3][0] }]
    return false unless BlueJohtoBlackthornApproach.city_map?(rooms[0]) && rooms.uniq.size == 4 &&
                        gates.map(&:first) == rooms.first(3)
    return false unless actors.is_a?(Array) && actors.size == 3 && actors[1] != actors[2] && actors[0] != gates[2][1] &&
                        actors.all? { |id| id.is_a?(Integer) && id.positive? } &&
                        whirlpool_hm.is_a?(String) && %w[HM06 HMWHIRLPOOL].include?(whirlpool_hm) &&
                        tm.is_a?(String) && tm.match?(/\ATM[A-Z0-9_]{1,35}\z/) &&
                        defined?(pbRgssExists?) && rooms.all? { |id| pbRgssExists?(format("Data/Map%03d.rxdata", id)) } &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add)
    wires = gates.map { |a, b, c, d| [a, b, c.dup.freeze, d.dup.freeze].freeze }.freeze
    bind = [rooms.freeze, wires, actors.dup.freeze, whirlpool_hm.to_sym, tm.to_sym].freeze
    return @binding == bind if @binding
    @binding = bind
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_dragon_den, proc { |_scene, _change| sync })
    true
  end

  def self.active?
    !!(@binding && BlueJohtoBlackthornApproach.arrived? && BlueJohtoClairGym.clair_won?)
  end

  def self.state
    BlueJohtoBlackthorn.record if @binding
  end

  def self.flags
    BlueJohtoBlackthorn.progress if state
  end

  def self.receipt(flags)
    return nil unless flags.is_a?(Hash)
    return {} unless flags.key?(KEY)
    data = flags[KEY]
    return nil unless data.is_a?(Hash) && data.values.all? { |v| v == true } &&
                      data.keys.sort_by(&:to_s) == ORDER.first(data.size).sort
    return nil if data["rising"] && !BlueJohtoBlackthorn.rising_earned?
    data
  end

  def self.earned_rising?
    return false unless active?
    data = receipt(flags)
    !!(data && data["rising"])
  end

  def self.lake_map?(mid)
    !!(@binding && @binding[0][2] == mid)
  end

  def self.event(i, id, name)
    return nil unless @binding && $game_map && $game_map.map_id == @binding[0][i]
    actor = $game_map.events[id]
    actor if actor && actor.respond_to?(:name) && actor.name == PREFIX + name
  end

  def self.facing?(actor)
    return false unless actor && $game_player
    step = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    step && [$game_player.x + step[0], $game_player.y + step[1]] == [actor.x, actor.y]
  end

  def self.touch?(i)
    _, id, xy, _ = @binding[1][i]
    gate = event(i, id, "GO#{i}")
    gate && $game_player && [gate.x, gate.y] == xy && [$game_player.x, $game_player.y] == xy
  end

  def self.debug?
    $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
  end

  def self.enter(i)
    return false unless active? && i.is_a?(Integer) && (0..2).cover?(i) && touch?(i) && !@busy && !debug?
    local = flags
    data = receipt(local)
    pre = [nil, "foyer", "whirl"][i]
    return false unless data && !local.frozen? && (pre.nil? || data[pre]) &&
                        defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    goal = @binding[1][i][3]
    entered = false
    @busy = true
    begin
      pbFadeOutIn do
        next unless active? && touch?(i) && flags.equal?(local) && receipt(local) == data
        BlueRegionTravel.move_to(goal)
        next unless active? && $game_map && $game_player && flags.equal?(local) && !local.frozen? &&
                    [$game_map.map_id, $game_player.x, $game_player.y, $game_player.direction] == goal
        now = receipt(local)
        next unless now && (pre.nil? || now[pre])
        key = GATE_RECEIPTS[i]
        local[KEY] = now.merge(key => true) unless now[key]
        sync
        entered = true
      end
    ensure
      @busy = false
    end
    entered
  end

  def self.visual(actor, open)
    return false unless actor && $game_self_switches
    key = [$game_map.map_id, actor.id, "A"]
    if !!$game_self_switches[key] != open
      $game_self_switches[key] = open
      actor.refresh if actor.respond_to?(:refresh)
    end
    true
  end

  def self.sync
    return false unless @binding && $game_map && @binding[0][2, 2].include?($game_map.map_id)
    data = receipt(flags)
    if lake_map?($game_map.map_id)
      visual(event(2, @binding[2][0], "WHIRL"), !!(data && data["whirl"]))
    else
      visual(event(3, @binding[2][2], "CLAIR"), !!(data && data["trial"]))
    end
  end

  def self.whirl_performer
    rec = state
    local = flags
    return nil unless active? && rec && local.is_a?(Hash) && $PokemonGlobal && $PokemonGlobal.surfing &&
                      local["rocket_hq_whirlpool_received"] == true && defined?(BlueRegions) &&
                      BlueJohtoWhirlpoolField.configured_for?(@binding[3]) &&
                      BlueJohtoWhirlpoolField.hm_record(@binding[3]) && $bag && $bag.has?(@binding[3]) &&
                      BlueRegions.field_access(rec, "JOHTO", "WHIRLPOOL", true) == :allowed && $player
    $player.party.find { |mon| mon && mon.respond_to?(:able?) && mon.able? &&
                                 mon.respond_to?(:hasMove?) && mon.hasMove?(:WHIRLPOOL) }
  end

  def self.whirlpool
    return false unless active? && !@busy && !debug?
    stone = event(2, @binding[2][0], "WHIRL")
    return false unless stone && [stone.x, stone.y] == [11, 9] && facing?(stone) &&
                        [$game_player.x, $game_player.y, $game_player.direction] == [10, 9, 6]
    local = flags
    data = receipt(local)
    member = whirl_performer
    return false unless data && data["lake"] && !data["whirl"] && !local.frozen? &&
                        member && defined?(pbHiddenMoveAnimation) && $game_self_switches && !stone.through
    @busy = true
    begin
      return false unless pbConfirmMessage(_INTL("Usar Whirlpool para atravessar o lago?")) && !debug?
      return false unless facing?(stone) && whirl_performer.equal?(member) && flags.equal?(local) &&
                          receipt(local).equal?(data)
      pbHiddenMoveAnimation(member)
      return false unless event(2, @binding[2][0], "WHIRL").equal?(stone) && facing?(stone) &&
                          whirl_performer.equal?(member) && flags.equal?(local) && receipt(local).equal?(data) &&
                          !local.frozen? && !stone.through
      after = data.merge("whirl" => true)
      local[KEY] = after
      unless visual(stone, true) && stone.through
        local[KEY] = data
        visual(stone, false)
        return false
      end
      pbMessage(_INTL("O redemoinho se dissipou; atravesse a água usando Surf."))
      true
    ensure
      @busy = false
    end
  end

  def self.trial
    return false unless active? && !@busy && facing?(event(3, @binding[2][1], "MASTER"))
    local = flags
    data = receipt(local)
    return false unless data && data["shrine"] && !local.frozen?
    if data["trial"]
      pbMessage(_INTL("Mestre: Você já respondeu à prova. Fale com Clair no santuário."))
      return true
    end
    @busy = true
    begin
      BlueJohtoBlackthorn::DRAGON_TRIAL.each do |prompt, answers, expected|
        return false unless active? && flags.equal?(local) && receipt(local).equal?(data) &&
                            facing?(event(3, @binding[2][1], "MASTER"))
        got = pbMessage(_INTL(prompt), answers.map { |a| _INTL(a) } + [_INTL("Voltar")], answers.size + 1)
        if got != expected
          pbMessage(_INTL("Mestre: Pense com calma. Você pode voltar e tentar de novo.")) if got.is_a?(Integer) &&
                                                                                           (0...answers.size).cover?(got)
          return false
        end
      end
      return false unless active? && flags.equal?(local) && receipt(local).equal?(data) &&
                          facing?(event(3, @binding[2][1], "MASTER")) && !local.frozen?
      local[KEY] = data.merge("trial" => true)
      sync
      pbMessage(_INTL("Mestre: A prova está concluída. Clair veio reconhecer sua vitória."))
      true
    ensure
      @busy = false
    end
  end

  def self.rising(local, data)
    shared = state
    return false unless active? && data["trial"] && !local.frozen? && shared && defined?(BlueRegions)
    return true if data["rising"] && BlueJohtoBlackthorn.rising_earned?
    return false if BlueJohtoBlackthorn.rising_earned? # no new receipt from a legacy badge
    milestones = shared["achievements"]
    return false unless milestones.is_a?(Hash) && BlueRegions.respond_to?(:crystal_total)
    prior = milestones.fetch("JOHTO", [])
    return false unless prior.is_a?(Array) && !prior.include?("RISING")
    prospective = shared.merge("achievements" => milestones.merge("JOHTO" => prior + ["RISING"]))
    return false unless BlueRegions.crystal_total(prospective, 0) == BlueRegions.crystal_total(shared, 0) + 1
    return false unless BlueRegions.award(shared, "JOHTO", "RISING") == true
    local[KEY] = data.merge("rising" => true)
    pbMessage(_INTL("Clair: Você ganhou a Insígnia Rising de Johto e uma esmeralda."))
    true
  end

  def self.grant_tm(local, data)
    return false unless data["rising"] && !data["tm"] && !local.frozen? &&
                        defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    id, bag = @binding[4], $bag
    item = GameData::Item.try_get(id)
    return false unless item && item.respond_to?(:is_TM?) && item.is_TM? && item.respond_to?(:move) &&
                        item.move == :DRAGONPULSE && item.respond_to?(:pocket) &&
                        bag && bag.respond_to?(:pockets) && bag.respond_to?(:quantity) && bag.respond_to?(:add_all)
    before = bag.quantity(id)
    return false unless before.is_a?(Integer) && before >= 0
    pockets, i = bag.pockets, item.pocket
    return false unless (pockets.is_a?(Hash) || pockets.is_a?(Array)) && !pockets.frozen?
    return false unless i.is_a?(Integer) && i > 0
    return false if pockets.is_a?(Array) && i >= pockets.length
    pocket = pockets[i]
    return false unless pocket.is_a?(Array) && !pocket.frozen? && pocket.all? { |v|
      v.nil? || v.is_a?(Array) && v.size == 2 && v[0].is_a?(Symbol) && v[1].is_a?(Integer)
    }
    backup = pocket.map { |v| v.nil? ? nil : v.dup }
    committed = false
    begin
      return false unless bag.add_all(id, 1) == true && bag.quantity(id) == before + 1 &&
                          $bag.equal?(bag) && bag.pockets.equal?(pockets) && pockets[i].equal?(pocket)
      sort = proc { |a| [a[0].to_s, a[1]] }
      return false unless backup.compact.reject { |a| a[0] == id }.sort_by(&sort) ==
                          pocket.compact.reject { |a| a[0] == id }.sort_by(&sort)
      local[KEY] = data.merge("tm" => true)
      committed = true
    ensure
      unless committed
        pocket.replace(backup)
        pockets[i] = pocket unless pockets[i].equal?(pocket)
      end
    end
  rescue StandardError
    false
  end

  def self.reward
    return false unless active? && !@busy && facing?(event(3, @binding[2][2], "CLAIR"))
    local = flags
    data = receipt(local)
    return false unless data && data["trial"] && !local.frozen?
    @busy = true
    begin
      return false unless rising(local, data)
      return false unless active? && flags.equal?(local) && facing?(event(3, @binding[2][2], "CLAIR"))
      data = receipt(local)
      return false unless data
      return true if data["tm"]
      unless grant_tm(local, data)
        pbMessage(_INTL("Clair: Sua TM de Dragon Pulse está reservada. A saída continua livre."))
        return false
      end
      pbMessage(_INTL("Você recebeu a TM de Dragon Pulse."))
      true
    ensure
      @busy = false
    end
  end
end
