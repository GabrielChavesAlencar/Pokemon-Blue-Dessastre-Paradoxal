# Only the trail and southern reception of Laverre; no factory/gym/next-route flags.
module BlueKalosLaverreTrail
  READY_FILE = "Data/blue-kalos-laverre-trail-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_LAVERRE_TRAIL_V1_READY".freeze
  TRAINERS = {nash: [:BLUE_KALOS_R14_RANGER, "Nash", "r14_nash_won"],
              anina: [:BLUE_KALOS_R14_HEX, "Anina", "r14_anina_won"]}.freeze

  def self.flags
    return nil unless defined?(BlueKalosPrismTower)
    BlueKalosPrismTower.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.route_open?
    !!(flags && ready? && defined?(BlueKalosPowerGenerator) &&
       BlueKalosPowerGenerator.power_online? && BlueKalosPrismTower.voltage_open?)
  end

  def self.route_blocked
    return unless flags
    pbMessage(_INTL("A Rota 14 só abre depois que a usina voltar a funcionar e você vencer Clemont."))
  end

  def self.trail_sign
    return unless flags
    pbMessage(_INTL("Trilha de Laverre. Use a passarela para seguir a pé, ou explore as lagoas com Surf."))
  end

  def self.frontier
    return unless flags
    pbMessage(_INTL("Laverre. Por enquanto, só a praça de entrada está aberta. A Rota 14 fica ao sul."))
  end

  def self.toxic
    local = flags
    return false unless local && route_open? && local["r14_tm06_received"] != true
    item = GameData::Item.try_get(:TM06)
    return false unless item && item.respond_to?(:move) && item.move == :TOXIC
    return false unless pbReceiveItem(:TM06)
    local["r14_tm06_received"] = true
    true
  end

  def self.battle(key)
    local = flags
    info = TRAINERS[key]
    return false unless local && info && route_open?
    kind, name, win = info
    return false if local[win] == true
    return false unless defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        defined?(BattleCreationHelperMethods) &&
                        BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
                        BlueKalosOpening.has_partner? && $game_temp &&
                        $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    begin
      outcome = TrainerBattle.start_core(kind, name, 0)
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
    return false unless outcome == 1 && flags.equal?(local) && route_open?
    local[win] = true
    true
  end
end
