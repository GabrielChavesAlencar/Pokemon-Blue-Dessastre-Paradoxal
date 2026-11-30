# Route 7 episode, loaded only by a future shared install.
# Essentials 21.1 WildBattle.start_core returns the actual outcome; its
# boolean wrapper would treat a successful escape as a win for this gate.
module BlueKalosRouteSeven
  READY_FILE = "Data/blue-kalos-route-seven-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_ROUTE_SEVEN_V1_READY".freeze
  RESULTS = {1 => "defeated", 4 => "caught"}.freeze
  MOVES = [:TACKLE, :DEFENSECURL, :AMNESIA, :LICK].freeze

  def self.flags
    return nil unless defined?(BlueKalosCamphrier) && BlueKalosCamphrier.r05_open?
    BlueKalosCamphrier.flags
  end

  def self.bridge_open?
    local = flags
    !!(local && RESULTS.value?(local["r07_snorlax_result"]))
  end

  def self.bridge_blocked
    return unless flags
    if flags["palace_flute_loan"] == true
      pbMessage(_INTL("A Flauta Poké já está disponível. Fale com o guardião da ponte para acordar Snorlax."))
    else
      pbMessage(_INTL("Snorlax bloqueia a ponte. Vá ao Palácio Parfum buscar a Flauta Poké e volte para falar com o guardião."))
    end
  end

  def self.bridge_sign
    return unless flags
    if bridge_open?
      pbMessage(_INTL("A ponte está livre. Siga para a parte oeste da Rota 7."))
    else
      bridge_blocked
    end
  end

  def self.ready?
    defined?(WildBattle) && WildBattle.respond_to?(:start_core) &&
      defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
      File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.foe
    return unless GameData::Species.try_get(:SNORLAX) &&
                  GameData::Item.try_get(:SITRUSBERRY) &&
                  MOVES.all? { |move| GameData::Move.try_get(move) }
    mon = Pokemon.new(:SNORLAX, 15)
    mon.shiny = false
    mon.super_shiny = false
    mon.ability_index = rand(2)
    mon.item = :SITRUSBERRY
    mon.forget_all_moves
    MOVES.each { |move| mon.learn_move(move) }
    mon
  end

  def self.encounter_context?(local, player, map, temp)
    !!(local && flags.equal?(local) && local["palace_flute_loan"] == true &&
       !local.key?("r07_snorlax_result") && player && $player.equal?(player) &&
       map && $game_map.equal?(map) && BlueKalosOpening.has_partner? && ready? &&
       temp && $game_temp.equal?(temp) && temp.battle_rules.empty? &&
       !BattleCreationHelperMethods.skip_battle?)
  end

  def self.play_flute
    return false if @engaged
    local = flags
    return false unless local
    return false if bridge_open?
    if local.key?("r07_snorlax_result")
      pbMessage(_INTL("O registro do Snorlax não pôde ser lido. O guardião não vai repetir um encontro já registrado."))
      return false
    end
    unless local["palace_flute_loan"] == true
      bridge_blocked
      return false
    end
    unless BlueKalosOpening.has_partner?
      pbMessage(_INTL("O guardião pede que você volte com um Pokémon capaz de batalhar."))
      return false
    end
    player, map, temp = $player, $game_map, $game_temp
    return false unless encounter_context?(local, player, map, temp)
    # Keep the guard throughout both dialogs and the native encounter.
    @engaged = true
    begin
      prompt = _INTL("Guardião: Posso tocar a flauta? A ponte só fica livre se você derrotar ou capturar Snorlax.")
      return false unless pbConfirmMessage(prompt) && encounter_context?(local, player, map, temp)
      snorlax = foe
      return false unless snorlax
      pbMessage(_INTL("O guardião tocou a Flauta Poké. Snorlax despertou!"))
      # A map/party change or foreign rule during either dialog must not give
      # this script ownership of the next battle or grant it a skipped win.
      return false unless encounter_context?(local, player, map, temp)
      begin
        setBattleRule("single", "canRun", "cannotLose", "outcome", -1)
        encounter_rules = temp.battle_rules.dup
        outcome = WildBattle.start_core(snorlax)
      rescue StandardError
        temp.clear_battle_rules if encounter_rules && temp.battle_rules == encounter_rules
        raise
      end
      result = RESULTS[outcome]
      unless result
        if outcome == 3
          pbMessage(_INTL("Snorlax voltou a dormir. O guardião pode tentar outra vez quando você estiver pronto."))
        end
        return false
      end
      return false unless flags.equal?(local) && local["palace_flute_loan"] == true &&
                          !local.key?("r07_snorlax_result")
      local["r07_snorlax_result"] = result
      pbMessage(_INTL("Guardião: A ponte está livre. Você já pode seguir para oeste."))
      true
    ensure
      @engaged = false
    end
  end

  def self.west_sign
    return unless bridge_open?
    pbMessage(_INTL("O caminho margeia o rio. A entrada da caverna adiante ainda está fechada."))
  end
end
