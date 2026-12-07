# Laverre center and two native optional rewards. No gym or factory gating.
module BlueKalosLaverreServices
  READY_FILE = "Data/blue-kalos-laverre-services-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_LAVERRE_SERVICES_V1_READY".freeze
  STOCK = [:POKEBALL, :GREATBALL, :SUPERPOTION, :HYPERPOTION, :REVIVE, :REPEL,
           :PROTEIN, :IRON, :CALCIUM, :ZINC, :CARBOS, :HPUP].freeze
  GHOSTS = [:GASTLY, :HAUNTER, :GENGAR].freeze
  RIBBON_EVENT = [5075, 3201, "KALOS_LAVERRE_EFFORT", 7, 4].freeze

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

  def self.effort_total(lead)
    return nil unless defined?(Pokemon::EV_LIMIT) && defined?(Pokemon::EV_STAT_LIMIT) &&
                      lead && lead.ev.is_a?(Hash) && defined?(GameData::Stat)
    stats = []
    GameData::Stat.each_main { |stat| stats << stat.id }
    return nil if stats.empty? || stats.uniq != stats || !(lead.ev.keys - stats).empty?
    values = stats.map { |id| lead.ev.fetch(id, 0) }
    return nil unless values.all? { |value| value.is_a?(Integer) && value.between?(0, Pokemon::EV_STAT_LIMIT) }
    sum = values.sum
    sum <= Pokemon::EV_LIMIT ? sum : nil
  end

  def self.effort_ribbon
    local, player, map, actor = flags, $player, $game_map, $game_player
    return false unless local && ready? && player && map && actor && actor.respond_to?(:pbFacingEvent)
    id, slot, name, x, y = RIBBON_EVENT
    events = map.events if map.respond_to?(:events)
    fan = events[slot] if events.is_a?(Hash)
    return false unless map.map_id == id && fan && fan.id == slot && fan.map_id == id &&
                        fan.name == name && [fan.x, fan.y] == [x, y] && actor.pbFacingEvent(true).equal?(fan)
    lead = player.party.first
    return false unless lead && !lead.egg? && GameData::Ribbon.try_get(:EFFORT)
    if lead.hasRibbon?(:EFFORT)
      pbMessage(_INTL("Seu primeiro Pokémon já tem a Fita de Esforço."))
      return false
    end
    total = effort_total(lead)
    if total.nil?
      pbMessage(_INTL("Não foi possível validar os pontos de esforço do primeiro Pokémon. Nenhuma fita foi concedida."))
      return false
    end
    unless total == Pokemon::EV_LIMIT
      pbMessage(_INTL("O primeiro Pokémon da equipe ainda pode ganhar pontos de esforço."))
      return false
    end
    return false unless flags.equal?(local) && $player.equal?(player) && $game_map.equal?(map) &&
                        $game_player.equal?(actor) && player.party.first.equal?(lead)
    lead.giveRibbon(:EFFORT)
    return false unless lead.hasRibbon?(:EFFORT)
    pbMessage(_INTL("{1} ganhou a Fita de Esforço!", lead.name))
    true
  end

  private_class_method :effort_total
end
