# Laverre center and two native optional rewards. No gym or factory gating.
module BlueKalosLaverreServices
  READY_FILE = "Data/blue-kalos-laverre-services-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_LAVERRE_SERVICES_V1_READY".freeze
  STOCK = [:POKEBALL, :GREATBALL, :SUPERPOTION, :HYPERPOTION, :REVIVE, :REPEL,
           :PROTEIN, :IRON, :CALCIUM, :ZINC, :CARBOS, :HPUP].freeze
  GHOSTS = [:GASTLY, :HAUNTER, :GENGAR].freeze

  def self.flags
    return nil unless defined?(BlueKalosLaverreTrail)
    BlueKalosLaverreTrail.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.entrance
    return unless flags
    pbMessage(_INTL("Rota 14 ao sul. A praça, o Centro Pokémon e o Clube Pokémon ficam ao norte."))
  end

  def self.district
    return unless flags
    pbMessage(_INTL("Praça de Laverre. Clube Pokémon a oeste; Centro Pokémon a leste. As outras saídas ainda estão fechadas."))
  end

  def self.heal
    return false unless flags && ready? && defined?($player) && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Enfermeira: Quer descansar seus Pokémon?"))
    $player.heal_party
    pbMessage(_INTL("Sua equipe está recuperada."))
    true
  end

  def self.mart
    return false unless flags && ready? && defined?($bag) && $bag
    stock = STOCK.select { |id| GameData::Item.try_get(id) }
    return false if stock.empty?
    pbPokemonMart(stock)
    true
  end

  def self.pc
    return false unless flags && ready? && $PokemonStorage
    pbPokeCenterPC
    true
  end

  def self.gengarite
    local = flags
    return false unless local && ready? && defined?($player) && $player &&
                        $player.has_pokedex && $player.pokedex && local["laverre_gengarite_received"] != true
    dex = $player.pokedex
    unless GHOSTS.any? { |id| GameData::Species.try_get(id) && dex.seen?(id) }
      pbMessage(_INTL("Médium: Volte depois de encontrar Gastly, Haunter ou Gengar."))
      return false
    end
    return false unless GameData::Item.try_get(:GENGARITE) && pbReceiveItem(:GENGARITE)
    local["laverre_gengarite_received"] = true
    true
  end

  def self.effort_ribbon
    return false unless flags && ready? && defined?($player) && $player
    lead = $player.party.first
    return false unless lead && !lead.egg? && lead.ev.is_a?(Hash) &&
                        GameData::Ribbon.try_get(:EFFORT)
    if lead.hasRibbon?(:EFFORT)
      pbMessage(_INTL("Seu primeiro Pokémon já tem a Fita de Esforço."))
      return false
    end
    total = 0
    GameData::Stat.each_main { |stat| total += lead.ev.fetch(stat.id, 0).to_i }
    unless total >= Pokemon::EV_LIMIT
      pbMessage(_INTL("O primeiro Pokémon da equipe ainda pode ganhar pontos de esforço."))
      return false
    end
    lead.giveRibbon(:EFFORT)
    return false unless lead.hasRibbon?(:EFFORT)
    pbMessage(_INTL("{1} ganhou a Fita de Esforço!", lead.name))
    true
  end
end
