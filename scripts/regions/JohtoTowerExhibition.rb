# J20 single optional organized battle, not the Battle Frontier streak service.
# No global hook or battle-facility registration.
module BlueJohtoTowerExhibition
  def self.play(map_id, event_id, x, y, stand_x, stand_y, kind, name, version)
    return false if @running
    return false unless context?(map_id, event_id, x, y, stand_x, stand_y, kind, name, version)
    return false unless record_for(kind, name, version) && healthy_party?
    @running = true
    begin
      return false unless pbConfirmMessage(_INTL("Fazer uma luta de exibição com três Pokémon aptos? Não vale prêmio nem sequência."))
      return false unless context?(map_id, event_id, x, y, stand_x, stand_y, kind, name, version) && healthy_party?
      record = record_for(kind, name, version)
      return false unless record
      opponent = record.to_trainer
      return false unless opponent && opponent.trainer_type == kind && opponent.version == version &&
                          opponent.party.is_a?(Array) && opponent.party.length == 3 &&
                          opponent.party.all? { |mon| mon && mon.respond_to?(:able?) && mon.able? }
      rules = PokemonChallengeRules.new
      rules.setDoubleBattle(false)   # Stock single-battle facility rule: three entrants.
      return false unless rules.ruleset.isValid?($player.party) && rules.ruleset.isValid?(opponent.party)
      won = pbOrganizedBattleEx(opponent, rules)
      pbMessage(_INTL("Fim da exibição. A saída da sala continua livre."))
      won == true
    ensure
      @running = false
    end
  end

  def self.context?(map_id, event_id, x, y, stand_x, stand_y, kind, name, version)
    return false unless [map_id, event_id, x, y, stand_x, stand_y].all? { |n| n.is_a?(Integer) } &&
                        map_id > 0 && event_id > 0 && [x, y, stand_x, stand_y].all? { |n| n >= 0 } &&
                        (x - stand_x).abs + (y - stand_y).abs == 1 &&
                        kind.is_a?(Symbol) && kind.to_s.match?(/\A[A-Z][A-Z0-9_]{0,49}\z/) &&
                        name.instance_of?(String) && name.match?(/\A[A-Za-z0-9_. -]{1,30}\z/) &&
                        version.instance_of?(Integer) && (0..99).cover?(version) &&
                        !$DEBUG && $game_temp && !$game_temp.in_battle &&
                        defined?(BlueJohtoPilot) && defined?(BlueJohtoEliteSeries) &&
                        $game_map && $game_map.map_id == map_id &&
                        $game_player && $game_player.respond_to?(:pbFacingEvent) &&
                        defined?(::PokemonChallengeRules) && respond_to?(:pbOrganizedBattleEx, true) &&
                        $PokemonGlobal && $PokemonGlobal.respond_to?(:challenge)
    state = BlueJohtoPilot.regional_state
    flags = state["johto_pilot"] if state
    return false unless flags.is_a?(Hash)
    receipt = BlueJohtoEliteSeries.receipt(flags)
    return false unless receipt.is_a?(Hash) && receipt["party"] && BlueJohtoEliteSeries.champion_defeated?
    # Do not initialize the shared native challenge, or enter while a
    # real challenge is in progress/resting.
    existing = $PokemonGlobal.challenge
    return false if existing && !(existing.respond_to?(:pbInProgress?) &&
                                     existing.respond_to?(:pbResting?) &&
                                     existing.pbInProgress? == false && existing.pbResting? == false)
    actor = $game_map.events[event_id]
    return false unless actor && actor.id == event_id && actor.x == x && actor.y == y &&
                        $game_player.x == stand_x && $game_player.y == stand_y &&
                        $game_player.pbFacingEvent(true).equal?(actor)
    script = "BlueJohtoTowerExhibition.play(#{map_id},#{event_id},#{x},#{y},#{stand_x},#{stand_y},:#{kind},\"#{name}\",#{version})"
    list = actor.list if actor.respond_to?(:list)
    list.is_a?(Array) && list.length == 2 && list[0].code == 355 &&
      list[0].parameters == [script] && list[1].code == 0
  end

  def self.record_for(kind, name, version)
    return nil unless defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:try_get)
    record = GameData::Trainer.try_get(kind, name, version)
    record if record && record.id == [kind, name, version] && record.respond_to?(:to_trainer)
  end

  # The native method heals the teams before and after its battle. Do not
  # expose it as a free healer for a damaged/statused or PP-spent party.
  def self.healthy_party?
    party = $player.party if $player && $player.respond_to?(:party)
    party.is_a?(Array) && party.length == 3 && party.all? do |mon|
      mon && mon.respond_to?(:able?) && mon.able? &&
        mon.hp == mon.totalhp && mon.status == :NONE &&
        mon.moves.all? { |move| move && move.pp == move.total_pp }
    end
  end

  private_class_method :context?, :record_for, :healthy_party?
end
