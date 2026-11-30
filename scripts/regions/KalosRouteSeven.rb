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

  def self.play_flute
    local = flags
    return false unless local
    return false if bridge_open?
    unless local["palace_flute_loan"] == true
      bridge_blocked
      return false
    end
    unless BlueKalosOpening.has_partner?
      pbMessage(_INTL("O guardião pede que você volte com um Pokémon capaz de batalhar."))
      return false
    end
    return false unless ready?
    return false unless pbConfirmMessage(_INTL("Guardião: Posso tocar a flauta? A ponte só fica livre se você derrotar ou capturar Snorlax."))
    # Debug Ctrl and no-able-party can return fake WIN in the native helper;
    # unrelated pending rules (from another event) must not be consumed.
    return false unless $game_temp && $game_temp.battle_rules.empty?
    return false if BattleCreationHelperMethods.skip_battle?
    snorlax = foe
    return false unless snorlax
    pbMessage(_INTL("O guardião tocou a Flauta Poké. Snorlax despertou!"))
    return false if BattleCreationHelperMethods.skip_battle?
    # A negative outcome variable is a no-op in Essentials 21.1 pbSet.
    # Preserve native blackout and capture behavior without a global slot.
    setBattleRule("single", "canRun", "cannotLose", "outcome", -1)
    begin
      outcome = WildBattle.start_core(snorlax)
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
    result = RESULTS[outcome]
    unless result
      if outcome == 3
        pbMessage(_INTL("Snorlax voltou a dormir. O guardião pode tentar outra vez quando você estiver pronto."))
      end
      return false
    end
    current = flags
    return false unless current.equal?(local)
    local["r07_snorlax_result"] = result
    pbMessage(_INTL("Guardião: A ponte está livre. Você já pode seguir para oeste."))
    true
  end

  def self.west_sign
    return unless bridge_open?
    pbMessage(_INTL("O caminho margeia o rio. A entrada da caverna adiante ainda está fechada."))
  end
end
