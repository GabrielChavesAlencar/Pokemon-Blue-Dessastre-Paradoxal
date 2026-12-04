# Author-owned Pryce + Lance reward seam, no native Whirlpool handler here.
module BlueJohtoPryce
  CITY = 608
  KEY = "mahogany_pryce_gym_authored_v1".freeze
  LEADER = :BLUE_JOHTO_LEADER_PRYCE_AUTH
  HM = [:HM06, :HMWHIRLPOOL].freeze
  KEYS = %w[west east gate won tm].freeze
  PREFIX = "JH_J14_PRYCE_GYM_".freeze

  def self.register(map, gate, landing)
    return false unless map.is_a?(Integer) && (1..999).cover?(map) && !(600..699).cover?(map) &&
                        gate.is_a?(Integer) && gate.positive? && landing.is_a?(Array) && landing.size == 2 &&
                        landing.all? { |n| n.is_a?(Integer) && n >= 0 }
    return false unless defined?(BlueJohtoRocketHQ) && defined?(pbRgssExists?) &&
                        [CITY, map].all? { |id| pbRgssExists?(format("Data/Map%03d.rxdata", id)) } &&
                        defined?(EventHandlers) && EventHandlers.respond_to?(:add)
    proposal = [map, gate, landing.dup.freeze].freeze
    return @binding == proposal if @binding
    @binding = proposal
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_pryce_gate_refresh,
                      proc { |_scene, _changed| refresh_gate })
    true
  end

  def self.state
    BlueJohtoPilot.regional_state if @binding && defined?(BlueJohtoPilot)
  end

  def self.hq_done?
    return false unless state && defined?(BlueJohtoRocketHQ)
    authored = BlueJohtoRocketHQ.progress
    all = BlueJohtoPilot.progress
    authored.is_a?(Hash) && authored["clear"] == true && all.is_a?(Hash) && all["rocket_hq_cleared"] == true
  end

  def self.earned?(key)
    shared = state
    shared && defined?(BlueRegions) && BlueRegions.local_achievements(shared, "JOHTO").include?(key)
  end

  def self.progress(create = false)
    return nil unless state
    flags = BlueJohtoPilot.progress
    return nil unless flags.is_a?(Hash)
    return create ? (flags[KEY] = {}) : {} unless flags.key?(KEY)
    entry = flags[KEY]
    return nil unless entry.is_a?(Hash) && entry.all? { |k, v| KEYS.include?(k) && v == true }
    return nil if entry["gate"] && !(entry["west"] && entry["east"])
    return nil if entry["won"] && !entry["gate"]
    return nil if entry["tm"] && !entry["won"]
    entry
  end

  def self.in_gym?(room)
    @binding && room == @binding[0] && $game_map && $game_map.map_id == room && state
  end

  def self.find_actor(room, name)
    return nil unless in_gym?(room)
    actors = $game_map.events.values.select { |e| e.respond_to?(:name) && e.name == PREFIX + name }
    actors[0] if actors.length == 1
  end

  def self.facing?(actor)
    return false unless actor && $game_player
    delta = {2 => [0, 1], 4 => [-1, 0], 6 => [1, 0], 8 => [0, -1]}[$game_player.direction]
    delta && [$game_player.x + delta[0], $game_player.y + delta[1]] == [actor.x, actor.y]
  end

  def self.refresh_gate
    return false unless @binding && in_gym?(@binding[0]) && $game_self_switches
    gate = $game_map.events[@binding[1]]
    return false unless gate && gate.respond_to?(:name) && gate.name == PREFIX + "GATE"
    saved = progress
    return false unless saved
    should_open = saved["gate"] == true
    key = [@binding[0], @binding[1], "A"]
    if !!$game_self_switches[key] != should_open
      $game_self_switches[key] = should_open
      gate.refresh if gate.respond_to?(:refresh)
    end
    true
  end

  def self.enter(city, room, x, y)
    return false unless @binding && city == CITY && room == @binding[0] && [x, y] == @binding[2] &&
                        $game_map && $game_map.map_id == CITY && state
    unless hq_done? && earned?("MINERAL")
      pbMessage(_INTL("Pryce: O ginásio só volta a funcionar depois de encerrar o HQ Rocket e concluir Olivine."))
      return false
    end
    return false unless defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    pbFadeOutIn { BlueRegionTravel.move_to([room, x, y, 8]) }
    !!($game_map && $game_map.map_id == room)
  end

  def self.guide(room)
    return false unless in_gym?(room)
    if defined?(BlueJohtoElmRelay) && BlueJohtoElmRelay.reminder?(room, progress)
      pbMessage(_INTL("Guia: O recado já foi anotado. Procure a Torre de Rádio em Goldenrod pelo caminho habitual."))
    else
      pbMessage(_INTL("Guia: deslize até a válvula de cada lado. Depois passe pelo painel central."))
    end
    true
  end

  def self.valve(room, side)
    return false unless hq_done? && earned?("MINERAL") && [:west, :east].include?(side) &&
                        facing?(find_actor(room, side.to_s.upcase)) && $game_player.respond_to?(:pbTerrainTag)
    tag = $game_player.pbTerrainTag
    return false unless tag && tag.respond_to?(:ice) && tag.ice
    saved = progress(true)
    return false unless saved
    saved[side.to_s] = true
    pbMessage(_INTL("A válvula desta pista foi ajustada."))
    true
  end

  def self.open_gate(room)
    return false unless hq_done? && earned?("MINERAL") && facing?(find_actor(room, "CONSOLE"))
    entry = progress
    unless entry && entry["west"] && entry["east"]
      pbMessage(_INTL("Painel: Ajuste as duas válvulas do salão de gelo."))
      return false
    end
    entry["gate"] = true
    return false unless refresh_gate
    pbMessage(_INTL("As duas pistas responderam. A porta de Pryce abriu."))
    true
  end

  def self.real_item(item, kind, move)
    return nil unless item.is_a?(Symbol) && defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    data = GameData::Item.try_get(item)
    return nil unless data && data.respond_to?(kind) && data.public_send(kind) &&
                      data.respond_to?(:move) && data.move == move && data.respond_to?(:pocket)
    data
  end

  def self.grant_item(receipt, key, item, data, adopt_existing = false)
    bag = $bag
    return false unless receipt.is_a?(Hash) && !receipt.frozen? && !receipt[key] && data &&
                        bag && bag.respond_to?(:pockets) && bag.respond_to?(:quantity) && bag.respond_to?(:add_all)
    before = bag.quantity(item)
    return false unless before.is_a?(Integer) && before >= 0
    if adopt_existing && before.positive?
      receipt[key] = true
      return true
    end
    pockets = bag.pockets
    return false unless (pockets.is_a?(Hash) || pockets.is_a?(Array)) && !pockets.frozen?
    slot = data.pocket
    return false unless slot.is_a?(Integer) && slot > 0
    return false if pockets.is_a?(Array) && slot >= pockets.length
    items = pockets[slot]
    return false unless items.is_a?(Array) && !items.frozen? && items.all? { |v| v.nil? || v.is_a?(Array) && v.size == 2 }
    snapshot = items.map { |v| v.nil? ? nil : v.dup }
    had_receipt, old_receipt = receipt.key?(key), receipt[key]
    committed = false
    begin
      return false unless bag.add_all(item, 1) == true && bag.quantity(item) == before + 1 &&
                          $bag.equal?(bag) && bag.pockets.equal?(pockets) && pockets[slot].equal?(items)
      sort_key = proc { |item_slot| [item_slot[0].to_s, item_slot[1]] }
      return false unless snapshot.compact.reject { |v| v[0] == item }.sort_by(&sort_key) ==
                          items.compact.reject { |v| v[0] == item }.sort_by(&sort_key)
      receipt[key] = true
      committed = true
    ensure
      unless committed
        items.replace(snapshot)
        pockets[slot] = items unless pockets[slot].equal?(items)
        if had_receipt
          receipt[key] = old_receipt
        else
          receipt.delete(key)
        end
      end
    end
  rescue StandardError
    false
  end

  def self.finalize(saved, reward)
    return false unless saved["won"] && state && defined?(BlueRegions)
    shared = state
    new_badge = false
    unless earned?("GLACIER")
      achievements = shared["achievements"]
      return false unless achievements.is_a?(Hash) && BlueRegions.respond_to?(:crystal_total)
      prior = achievements.fetch("JOHTO", [])
      return false unless prior.is_a?(Array) && !prior.include?("GLACIER")
      projected = shared.merge("achievements" => achievements.merge("JOHTO" => prior + ["GLACIER"]))
      return false unless BlueRegions.crystal_total(projected, 0) == BlueRegions.crystal_total(shared, 0) + 1
      return false unless BlueRegions.award(shared, "JOHTO", "GLACIER") == true
      new_badge = true
    end
    room = $game_map&.map_id
    relay = defined?(BlueJohtoElmRelay) && BlueJohtoElmRelay.prepare_from_pryce(room, saved)
    pbMessage(_INTL("Pryce: Você ganhou a Insígnia Glacier de Johto e uma esmeralda.")) if new_badge
    BlueJohtoElmRelay.deliver_from_pryce(room, saved) if relay
    return true if saved["tm"]
    unless reward.to_s.match?(/\ATM[A-Z0-9_]{1,35}\z/) && grant_item(saved, "tm", reward, real_item(reward, :is_TM?, :ICYWIND))
      pbMessage(_INTL("Pryce: A TM de Icy Wind continua reservada para você."))
      return false
    end
    pbMessage(_INTL("Você recebeu a TM de Icy Wind."))
    true
  end

  def self.same_challenge?(room, saved, original_state, actor)
    state.equal?(original_state) && hq_done? && earned?("MINERAL") &&
      progress.equal?(saved) && find_actor(room, "PRYCE").equal?(actor) &&
      facing?(actor) && refresh_gate
  end
  private_class_method :same_challenge?

  def self.battle(room, reward)
    actor = find_actor(room, "PRYCE")
    original_state = state
    return false unless hq_done? && earned?("MINERAL") && facing?(actor)
    saved = progress
    return false unless saved && saved["west"] && saved["east"] && saved["gate"] && refresh_gate
    return finalize(saved, reward) if saved["won"]
    if earned?("GLACIER")
      pbMessage(_INTL("Pryce: Sua Insígnia Glacier já foi registrada antes."))
      return false
    end
    version = defined?(BlueStory) && BlueStory.respond_to?(:stage) && BlueStory.stage == 3 ? 1 : 0
    return false unless defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
                        GameData::Trainer.exists?(LEADER, "Pryce", version) && defined?(TrainerBattle) &&
                        TrainerBattle.respond_to?(:start) && $player &&
                        $player.party.any? { |mon| mon && mon.respond_to?(:able?) && mon.able? }
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless pbConfirmMessage(_INTL("Desafiar Pryce?"))
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless same_challenge?(room, saved, original_state, actor)
    return false unless TrainerBattle.start(LEADER, "Pryce", version) == true &&
                        same_challenge?(room, saved, original_state, actor)
    saved["won"] = true
    finalize(saved, reward)
  end

  def self.lance_reward(room, actor_id, hm)
    return false unless defined?(BlueJohtoRocketHQ) && BlueJohtoRocketHQ.in_room?(room, 3)
    actor = BlueJohtoRocketHQ.actor("bank")
    return false unless actor && actor.respond_to?(:id) && actor.id == actor_id && facing?(actor)
    if !hq_done? || !earned?("GLACIER") || !progress || !progress["won"]
      return BlueJohtoRocketHQ.lance_bank(room)
    end
    flags = BlueJohtoPilot.progress
    return false unless flags.is_a?(Hash)
    if flags["rocket_hq_whirlpool_received"] == true
      pbMessage(_INTL("Lance: O HM de Whirlpool já foi registrado."))
      return true
    end
    data = real_item(hm, :is_HM?, :WHIRLPOOL) if HM.include?(hm)
    unless data && defined?(BlueJohtoWhirlpoolField) &&
           BlueJohtoWhirlpoolField.configured_for?(hm)
      pbMessage(_INTL("Lance: A entrega de Whirlpool ainda não está disponível."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Receber o HM nativo de Whirlpool?"))
    return false unless hq_done? && earned?("GLACIER") && BlueJohtoRocketHQ.in_room?(room, 3) &&
                        BlueJohtoPilot.progress.equal?(flags) && BlueJohtoWhirlpoolField.configured_for?(hm) &&
                        real_item(hm, :is_HM?, :WHIRLPOOL)
    unless grant_item(flags, "rocket_hq_whirlpool_received", hm, data, true)
      pbMessage(_INTL("Lance: Guardei o HM para quando houver espaço na Bolsa."))
      return false
    end
    pbMessage(_INTL("Lance: Use Whirlpool apenas nos redemoinhos que puder atravessar."))
    true
  end
end
