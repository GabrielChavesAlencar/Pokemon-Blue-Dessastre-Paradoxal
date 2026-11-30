# Local Route 19/Snowbelle activity only; no campaign triggers.
module BlueKalosSnowbelleApproach
  READY_FILE = "Data/blue-kalos-snowbelle-approach-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_SNOWBELLE_APPROACH_V1_READY".freeze
  TRAINERS = {rosa: ["Rosa", "kalos_r19_rosa_won"], lina: ["Lina", "kalos_r19_lina_won"]}.freeze
  STOCK = [:ULTRABALL, :HYPERPOTION, :MAXPOTION, :ICEHEAL, :FULLHEAL, :REVIVE, :MAXREPEL].freeze

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.flags
    return nil unless ready? && defined?(BlueKalosCouriway)
    BlueKalosCouriway.flags
  end

  def self.couriway_post
    return BlueKalosCouriway.south_post unless flags
    pbMessage(_INTL("A passagem ao sul desce ao vale da Rota 19. A volta à estação fica ao norte."))
  end

  def self.marsh
    return unless flags
    pbMessage(_INTL("A Rota 19 desce por terrenos alagados. A passarela cruza o vale a oeste; não é necessário nadar."))
  end

  def self.bridge
    return unless flags
    pbMessage(_INTL("Snowbelle fica a oeste. Para voltar a Couriway, siga para leste e depois suba a trilha."))
  end

  def self.square
    return unless flags
    pbMessage(_INTL("Praça de Inverno. O Centro Pokémon fica a noroeste; a Rota 19, a leste."))
  end

  def self.closed
    return unless flags
    pbMessage(_INTL("Esta trilha está fechada. A saída aberta da cidade fica a leste."))
  end

  def self.bulk_up
    local = flags
    return false unless local && local["snowbelle_tm08_received"] != true
    item = GameData::Item.try_get(:TM08)
    return false unless item && item.respond_to?(:move) && item.move == :BULKUP
    unless pbReceiveItem(:TM08)
      pbMessage(_INTL("Volte quando houver espaço na mochila."))
      return false
    end
    local["snowbelle_tm08_received"] = true
    true
  end

  def self.heal
    local = flags
    return false unless local && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Quer descansar seus Pokémon?")) && flags.equal?(local)
    $player.heal_party
    pbMessage(_INTL("Sua equipe está recuperada."))
    true
  end

  def self.pc
    return false unless flags && $PokemonStorage
    pbPokeCenterPC
    true
  end

  def self.mart
    return false unless flags && $bag
    stock = STOCK.select { |id| GameData::Item.try_get(id) }
    return false if stock.empty?
    pbPokemonMart(stock)
    true
  end

  def self.battle(key)
    local = flags
    info = TRAINERS[key]
    return false unless local && info && local[info[1]] != true && BlueKalosOpening.has_partner? &&
                        defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
                        $game_temp && $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    name, receipt = info
    setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    begin
      outcome = TrainerBattle.start_core(:BLUE_KALOS_R19_RANGER, name, 0)
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
    return false unless outcome == 1 && flags.equal?(local)
    local[receipt] = true
    true
  end
end
