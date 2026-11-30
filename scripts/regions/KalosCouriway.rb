# Local events only. No link or story claim for the end of the Flare crisis.
module BlueKalosCouriway
  READY_FILE = "Data/blue-kalos-couriway-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_COURIWAY_V1_READY".freeze
  TRAINERS = {davi: [:BLUE_KALOS_R18_HIKER, "Davi", "kalos_r18_davi_won"],
              lia: [:BLUE_KALOS_R18_WALKER, "Lia", "kalos_r18_lia_won"]}.freeze
  STOCK = [:ULTRABALL, :HYPERPOTION, :MAXPOTION, :REVIVE, :FULLHEAL, :ESCAPEROPE, :SUPERREPEL].freeze

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.flags
    return nil unless ready? && defined?(BlueKalosOpening)
    BlueKalosOpening.flags
  end

  def self.route_sign
    return unless flags
    pbMessage(_INTL("Vale do Carvão. A trilha seca desce até Couriway. A margem oriental não é a saída."))
  end

  def self.mine
    return unless flags
    pbMessage(_INTL("O caminho da mina está fechado. Siga pelo vale até a estação de Couriway."))
  end

  def self.river
    return unless flags
    pbMessage(_INTL("A água passa abaixo da estação. A via principal e o Centro Pokémon ficam em terra firme."))
  end

  def self.south_post
    return unless flags
    pbMessage(_INTL("A saída sul está fechada. Volte à praça ou suba pela Rota 18."))
  end

  def self.station
    local = flags
    return false unless local
    unless local["couriway_tm89_received"] == true
      item = GameData::Item.try_get(:TM89)
      if item && item.respond_to?(:move) && item.move == :UTURN
        if pbReceiveItem(:TM89)
          local["couriway_tm89_received"] = true
          return true
        end
        pbMessage(_INTL("Volte com espaço na mochila para a MT."))
        return false
      end
    end
    pbMessage(_INTL("A estação está aberta para visita; não há embarque nesta plataforma."))
    false
  end

  def self.heal
    local = flags
    return false unless local && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Quer descansar seus Pokémon?")) && flags.equal?(local)
    $player.heal_party
    # Do not register any campaign respawn in this isolated branch.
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
    available = STOCK.select { |id| GameData::Item.try_get(id) }
    return false if available.empty?
    pbPokemonMart(available)
    true
  end

  def self.battle(key)
    local = flags
    info = TRAINERS[key]
    return false unless local && info && local[info[2]] != true && BlueKalosOpening.has_partner? &&
                        defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
                        $game_temp && $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    kind, name, receipt = info
    setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    begin
      outcome = TrainerBattle.start_core(kind, name, 0)
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
    return false unless outcome == 1 && flags.equal?(local)
    local[receipt] = true
    true
  end
end
