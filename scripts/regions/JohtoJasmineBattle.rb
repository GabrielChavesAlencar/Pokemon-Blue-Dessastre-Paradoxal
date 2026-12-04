# Joyful post-cure challenge, independent of Whirlpool and all field HMs.
module BlueJohtoJasmineBattle
  SAVE_KEY = "olivine_jasmine_gym_v1".freeze
  LEADER = :BLUE_JOHTO_LEADER_JASMINE_AUTHORED

  def self.context(room, event, create = false)
    return nil unless defined?(BlueJohtoJasmineResidence) &&
                      BlueJohtoJasmineResidence.gym_actor_present?(room, event)
    state = BlueJohtoPilot.regional_state
    return nil unless state && defined?(BlueRegions)
    flags = BlueJohtoAmphyCure.context(room)
    return nil unless flags.is_a?(Hash)
    unless flags.key?(SAVE_KEY)
      return [state, create ? (flags[SAVE_KEY] = {}) : {}]
    end
    progress = flags[SAVE_KEY]
    return nil unless progress.is_a?(Hash) &&
                      progress.all? { |key, value| ["won", "tm"].include?(key) && value == true } &&
                      (!progress["tm"] || progress["won"])
    [state, progress]
  end

  def self.local?(state, milestone)
    BlueRegions.local_achievements(state, "JOHTO").include?(milestone)
  end

  def self.iron_tail_tm(key)
    return false unless key.is_a?(Symbol) && key.to_s.match?(/\ATM[A-Z0-9_]{1,35}\z/) &&
                        defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    record = GameData::Item.try_get(key)
    return nil unless record && record.respond_to?(:is_TM?) && record.is_TM? &&
                      record.respond_to?(:move) && record.move == :IRONTAIL
    record
  end

  def self.award_mineral(state)
    return true if local?(state, "MINERAL")
    # The achievement contributes one emerald via the existing authoritative
    # score. Confirm that entitlement on a non-mutating view; no other item
    # or score-counter increment is written.
    achievements = state["achievements"]
    return false unless achievements.is_a?(Hash) && BlueRegions.respond_to?(:crystal_total)
    list = achievements.fetch("JOHTO", [])
    return false unless list.is_a?(Array) && !list.include?("MINERAL")
    prospective = state.merge("achievements" => achievements.merge("JOHTO" => list + ["MINERAL"]))
    return false unless BlueRegions.crystal_total(prospective, 0) == BlueRegions.crystal_total(state, 0) + 1
    return false unless BlueRegions.award(state, "JOHTO", "MINERAL") == true
    pbMessage(_INTL("Jasmine: Você ganhou a Insígnia Mineral de Johto e uma esmeralda!"))
    true
  end

  # Native bag registration and saved reward receipt are committed before
  # any item presentation. A failed or partial add restores the native pocket.
  def self.grant_tm(progress, item, catalog)
    bag = $bag
    return false unless progress["won"] && !progress["tm"] && !progress.frozen? &&
                        bag && bag.respond_to?(:pockets) && bag.respond_to?(:quantity) &&
                        bag.respond_to?(:add_all) && catalog.respond_to?(:pocket)
    pockets = bag.pockets
    return false unless (pockets.is_a?(Hash) || pockets.is_a?(Array)) && !pockets.frozen?
    slot = catalog.pocket
    return false unless slot.is_a?(Integer) && slot > 0
    return false if pockets.is_a?(Array) && slot >= pockets.length
    pocket = pockets[slot]
    return false unless pocket.is_a?(Array) && !pocket.frozen?
    return false unless pocket.all? { |entry| entry.nil? ||
      (entry.is_a?(Array) && entry.length == 2 && entry[0].is_a?(Symbol) && entry[1].is_a?(Integer)) }
    before = bag.quantity(item)
    return false unless before.is_a?(Integer) && before >= 0
    snapshot = pocket.map { |entry| entry.nil? ? nil : entry.dup }
    committed = false
    begin
      return false unless bag.add_all(item, 1) == true && bag.quantity(item) == before + 1
      return false unless $bag.equal?(bag) && bag.pockets.equal?(pockets) && pockets[slot].equal?(pocket)
      # Native auto-sort may reorder the other TMs, but cannot add/remove any.
      key = proc { |entry| [entry[0].to_s, entry[1]] }
      old_others = snapshot.compact.reject { |entry| entry[0] == item }.sort_by(&key)
      new_others = pocket.compact.reject { |entry| entry[0] == item }.sort_by(&key)
      return false unless old_others == new_others
      progress["tm"] = true
      committed = true
    ensure
      unless committed
        pocket.replace(snapshot)
        pockets[slot] = pocket unless pockets[slot].equal?(pocket)
        progress.delete("tm")
      end
    end
  rescue StandardError
    false
  end

  def self.finish(state, progress, item)
    return false unless progress["won"] && award_mineral(state)
    if progress["tm"]
      pbMessage(_INTL("Jasmine: Obrigada pela batalha. Amphy também agradece pela ajuda!"))
      return true
    end
    catalog = iron_tail_tm(item)
    unless catalog
      pbMessage(_INTL("Jasmine: Vou guardar a sua TM de Iron Tail até ela estar disponível."))
      return false
    end
    unless grant_tm(progress, item, catalog)
      pbMessage(_INTL("Jasmine: Sua TM de Iron Tail fica guardada aqui. Volte quando tiver espaço na Bolsa."))
      return false
    end
    pbMessage(_INTL("Você recebeu a TM de Iron Tail."))
    true
  end

  def self.same_challenge?(room, event, state, flags, actor)
    data = context(room, event)
    data && data[0].equal?(state) && BlueJohtoAmphyCure.context(room).equal?(flags) &&
      $game_map.events[event].equal?(actor) && local?(state, "STORM")
  end
  private_class_method :same_challenge?

  def self.challenge(room, event, reward)
    data = context(room, event)
    return false unless data
    state, progress = data
    flags = BlueJohtoAmphyCure.context(room)
    actor = $game_map.events[event]
    unless local?(state, "STORM")
      pbMessage(_INTL("Jasmine: O ginásio está aberto, mas para me desafiar você precisa da Insígnia Storm de Johto."))
      return false
    end
    return finish(state, progress, reward) if progress["won"]
    if local?(state, "MINERAL")
      pbMessage(_INTL("Jasmine: A Insígnia Mineral já está registrada neste save."))
      return false
    end
    version = (defined?(BlueStory) && BlueStory.respond_to?(:stage) && BlueStory.stage == 3) ? 1 : 0
    unless defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
           GameData::Trainer.exists?(LEADER, "Jasmine", version) &&
           defined?(TrainerBattle) && TrainerBattle.respond_to?(:start) && $player &&
           $player.party.any? { |pokemon| pokemon && pokemon.respond_to?(:able?) && pokemon.able? }
      pbMessage(_INTL("Jasmine: Volte para desafiar minha equipe quando tudo estiver pronto."))
      return false
    end
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless pbConfirmMessage(_INTL("Desafiar Jasmine?"))
    return false unless same_challenge?(room, event, state, flags, actor)
    return false if $DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL)
    return false unless TrainerBattle.start(LEADER, "Jasmine", version) == true &&
                        same_challenge?(room, event, state, flags, actor)
    won = context(room, event, true)
    return false unless won
    state, progress = won
    progress["won"] = true
    finish(state, progress, reward)
  end
end
