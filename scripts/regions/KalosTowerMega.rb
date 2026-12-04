# No battle engine patches or permanent party substitution.
module BlueKalosTowerMega
  READY_FILE = "Data/blue-kalos-tower-mega-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_TOWER_MEGA_V1_READY".freeze
  TRIAL_WIN = "shalour_mega_trial_passed".freeze
  MOVES = [:POWERUPPUNCH, :SWORDSDANCE, :METALSOUND, :BONERUSH].freeze

  def self.flags
    return nil unless defined?(BlueKalosShalourTower)
    BlueKalosShalourTower.flags
  end

  def self.ready?
    defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
      defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
      File.file?(READY_FILE) && !File.symlink?(READY_FILE) && File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.stairs_open?
    local = flags
    state = BlueKalosOpening.regional_state
    !!(local && state && local["shalour_korrina_won"] == true &&
      BlueKalosShalourTower.gym_open? && defined?(BlueRegions) && BlueRegions.known?("KALOS") &&
      BlueRegions.local_achievements(state, "KALOS").include?("RUMBLE"))
  end

  def self.tutorial_complete?
    local = flags
    !!(local && stairs_open? && local[TRIAL_WIN] == true)
  end

  def self.stairs_blocked
    return unless flags
    pbMessage(_INTL("A escada abre após vencer Korrina no ginásio de Shalour."))
  end

  def self.stair_sign
    return unless flags
    return stairs_blocked unless stairs_open?
    pbMessage(_INTL("Korrina espera no terraço."))
  end

  def self.low_sweep
    local = flags
    return false unless local && stairs_open? && ready?
    return false if local["tower_tm47_received"] == true
    tm = GameData::Item.try_get(:TM47)
    return false unless tm && tm.respond_to?(:move) && tm.move == :LOWSWEEP
    return false unless pbReceiveItem(:TM47)
    local["tower_tm47_received"] = true
    true
  end

  def self.loan(trainer)
    return nil unless GameData::Item.try_get(:LUCARIONITE) && GameData::Species.try_get(:LUCARIO)
    mon = Pokemon.new(:LUCARIO, 32, trainer, false)
    mon.item = :LUCARIONITE
    MOVES.each do |move|
      return nil unless GameData::Move.try_get(move)
      mon.learn_move(move)
    end
    mon.shiny = false
    return nil unless mon.hasMegaForm?
    mon
  end

  def self.give_ring(local)
    ring = GameData::Item.try_get(:MEGARING)
    return false unless ring && ring.has_flag?("MegaRing") && defined?($bag) && $bag
    return true if $bag.has?(:MEGARING) && local["tower_ring_received"] == true
    pbMessage(_INTL("Korrina: Este Mega Ring permite usar a Lucarionite durante nosso duelo."))
    return false unless $bag.has?(:MEGARING) || pbReceiveItem(:MEGARING)
    local["tower_ring_received"] = true
    true
  end

  def self.trial(trainer, lucario)
    return false if @trial_active
    temp = $game_temp
    return false unless trainer && $player.equal?(trainer) && lucario && temp &&
                        temp.respond_to?(:battle_rules) && temp.battle_rules.is_a?(Hash) &&
                        temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle? &&
                        defined?($stats) && $stats && $stats.respond_to?(:mega_evolution_count)
    stats = $stats
    before = stats.mega_evolution_count
    return false unless before.is_a?(Integer)
    original_party = trainer.party
    @trial_active = true
    begin
      trainer.party = [lucario]
      setBattleRule("single", "nopartner", "canLose", "cannotRun", "noExp", "noMoney", "outcome", -1)
      rules = temp.battle_rules
      owned_rules = rules.dup
      outcome = TrainerBattle.start_core(:BLUE_KALOS_TOWER_SUCCESSOR, "Korrina", 0)
      return false unless outcome == 1 && $player.equal?(trainer) &&
                          $game_temp.equal?(temp) && $stats.equal?(stats)
      after = stats.mega_evolution_count
      after.is_a?(Integer) && after > before
    ensure
      begin
        # The previous party belongs to this trainer only, not a replacement
        # player. Leave another event's rules intact even after an exception.
        trainer.party = original_party
        if rules && $game_temp.equal?(temp) && temp.battle_rules.equal?(rules) && rules == owned_rules
          temp.clear_battle_rules
        end
      ensure
        @trial_active = false
      end
    end
  end

  def self.offer_lucario(local, trainer)
    return false if local["tower_lucario_received"] == true
    if trainer.party.length >= Settings::MAX_PARTY_SIZE
      pbMessage(_INTL("Korrina: Lucario espera aqui. Volte quando tiver espaço na equipe."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Korrina: Quer levar este Lucario com você?"))
    mon = loan(trainer)
    return false unless mon
    pbAddToPartySilent(mon)
    return false unless trainer.party.any? { |member| member.equal?(mon) }
    local["tower_lucario_received"] = true
    true
  end

  def self.korrina
    local = flags
    return false unless local && stairs_open? && ready? && defined?($player) && $player
    trainer = $player
    return offer_lucario(local, trainer) if tutorial_complete?
    temporary = loan(trainer)
    return false unless temporary && give_ring(local)
    pbMessage(_INTL("Korrina: Use meu Lucario neste duelo. Mega Evolua e vença para completar o treino."))
    return false unless pbConfirmMessage(_INTL("Começar o duelo de Mega Evolução?"))
    unless trial(trainer, temporary) && flags.equal?(local) && $player.equal?(trainer)
      pbMessage(_INTL("Korrina: Tente novamente e use Mega Evolução durante a batalha."))
      return false
    end
    local[TRIAL_WIN] = true
    pbMessage(_INTL("Korrina: Você completou o treino! Seu rival espera na saída leste de Shalour."))
    offer_lucario(local, trainer)
    true
  end
end
