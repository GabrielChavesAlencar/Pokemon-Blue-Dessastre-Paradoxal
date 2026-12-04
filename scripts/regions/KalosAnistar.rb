# Isolated Anistar runtime source. It does not authorize entry from Route 17.
module BlueKalosAnistar
  REGION = "KALOS".freeze
  BADGE = "PSYCHIC".freeze
  FLARE_HOLO_SEEN = "anistar_flare_holo_seen".freeze
  READY_FILE = "Data/blue-kalos-anistar-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_ANISTAR_V1_READY".freeze
  ALIGNMENT = [:star, :moon, :sun].freeze
  ALIGNMENT_EVENTS = {
    star: [4005, "ANISTAR_ASTRAL_STAR", 19, 5].freeze,
    moon: [4004, "ANISTAR_ASTRAL_MOON", 7, 5].freeze,
    sun: [4006, "ANISTAR_ASTRAL_SUN", 13, 7].freeze
  }.freeze
  TRAINERS = {mira: ["Mira", "anistar_mira_won"], noa: ["Noa", "anistar_noa_won"]}.freeze
  STOCK = [:ULTRABALL, :HYPERPOTION, :MAXPOTION, :REVIVE, :FULLHEAL, :ESCAPEROPE, :SUPERREPEL].freeze

  def self.flags
    return nil unless defined?(BlueKalosRoute17Trail)
    BlueKalosRoute17Trail.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.open?
    !!(flags && ready? && BlueKalosRoute17Trail.open?)
  end

  def self.guide
    return unless open?
    pbMessage(_INTL("O Relógio Solar fica ao sul. Os dois prédios da praça são o Centro Pokémon e o observatório do ginásio."))
  end

  def self.sundial
    return unless open?
    pbMessage(_INTL("A sombra do ponteiro corta o arco de pedra. O Relógio Solar marca a passagem do dia, sem mover as estrelas."))
  end

  def self.sun_stone
    local = flags
    return false unless local && open? && local["anistar_sun_stone_taken"] != true
    return false unless GameData::Item.try_get(:SUNSTONE) && pbReceiveItem(:SUNSTONE)
    local["anistar_sun_stone_taken"] = true
    true
  end

  def self.heal
    return false unless open? && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Quer recuperar os Pokémon da sua equipe?")) && open?
    $player.heal_party
    pbSetPokemonCenter
    pbMessage(_INTL("Seus Pokémon estão recuperados."))
    true
  end

  def self.pc
    return false unless open? && $PokemonStorage
    pbPokeCenterPC
    true
  end

  def self.mart
    return false unless open? && $bag
    stock = STOCK.select { |id| GameData::Item.try_get(id) }
    return false if stock.empty?
    pbPokemonMart(stock)
    true
  end

  def self.clue
    return unless open?
    pbMessage(_INTL("Leia o céu da noite para o amanhecer: primeiro a estrela que indica o rumo; depois a lua que a acompanha; por fim, o sol."))
  end

  def self.alignment_contact?(local, symbol, map, actor)
    spec = ALIGNMENT_EVENTS[symbol]
    return false unless local && flags.equal?(local) && open? && spec &&
                        map && $game_map.equal?(map) && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent)
    events = map.events
    return false unless events.is_a?(Hash)
    id, name, x, y = spec
    event = events[id]
    !!(event && event.id == id && event.name == name && event.map_id == map.map_id &&
       [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event))
  end

  def self.align(symbol)
    return false if @alignment_active
    local, map, actor = flags, $game_map, $game_player
    return false unless alignment_contact?(local, symbol, map, actor)
    if local["anistar_alignment_complete"] == true
      pbMessage(_INTL("O céu do observatório está alinhado."))
      return false
    end
    label = case symbol
            when :star then _INTL("estrela")
            when :moon then _INTL("lua")
            when :sun then _INTL("sol")
            end
    previous_state = local.fetch("anistar_alignment_next", 0)
    @alignment_active = true
    begin
      return false unless pbConfirmMessage(_INTL("Este painel mostra {1}. Ativar?", label))
      return false unless alignment_contact?(local, symbol, map, actor) &&
                          local["anistar_alignment_complete"] != true &&
                          local.fetch("anistar_alignment_next", 0) == previous_state
      index = previous_state
      index = 0 unless index.is_a?(Integer) && (0...ALIGNMENT.length).cover?(index)
      if symbol != ALIGNMENT[index]
        local["anistar_alignment_next"] = 0
        pbMessage(_INTL("Os sinais se apagaram. Releia a placa no centro do observatório."))
        return false
      end
      next_index = index + 1
      local["anistar_alignment_next"] = next_index
      if next_index == ALIGNMENT.length
        local["anistar_alignment_complete"] = true
        pbMessage(_INTL("As três constelações se alinharam."))
      else
        pbMessage(_INTL("A placa registrou o sinal: {1}/{2}.", next_index, ALIGNMENT.length))
      end
      true
    ensure
      @alignment_active = false
    end
  end

  def self.battle(key)
    local = flags
    info = TRAINERS[key]
    return false unless local && info && open? && local[info[1]] != true
    return false unless BlueKalosLaverreGym.native_win?(:BLUE_KALOS_ANISTAR_PSYCHIC, info[0]) &&
                        flags.equal?(local) && open?
    local[info[1]] = true
    true
  end

  def self.arena_open?
    local = flags
    !!(local && open? && local["anistar_alignment_complete"] == true &&
      TRAINERS.values.all? { |_, win| local[win] == true })
  end

  def self.arena_blocked
    return unless flags
    pbMessage(_INTL("A passagem da arena exige alinhar o céu e vencer as duas treinadoras do observatório."))
  end

  def self.psychic_open?
    local = flags
    state = BlueKalosOpening.regional_state if local
    !!(local && arena_open? && state && local["anistar_olympia_won"] == true &&
      defined?(BlueRegions) && BlueRegions.known?(REGION) &&
      BlueRegions.local_achievements(state, REGION).include?(BADGE))
  end

  # The existing outbound portal plays the local incident before transferring.
  # Its return value is not a gate: all saves can still leave the gym.
  def self.flare_holo_exit_here?(event, map, actor)
    return false unless event && map && $game_map.equal?(map) && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor)
    events = map.events
    return false unless events.is_a?(Hash)
    !!(event.name == "Kalos Portal ANISTAR" && event.map_id == map.map_id &&
       events[event.id].equal?(event) && [event.x, event.y] == [13, 18] &&
       [actor.x, actor.y] == [13, 18])
  end

  def self.flare_holo_at_gym_exit(event)
    return false if @flare_holo_active
    local, map, actor = flags, $game_map, $game_player
    return false unless local && !local.key?(FLARE_HOLO_SEEN) && psychic_open? &&
                        flare_holo_exit_here?(event, map, actor)
    @flare_holo_active = true
    begin
      pbMessage(_INTL("Holo Caster: transmissão da Equipe Flare."))
      pbMessage(_INTL("Lysandre: Sou o líder da Equipe Flare. Pretendo usar a arma suprema contra quem ficar fora do nosso grupo."))
      pbMessage(_INTL("O sinal caiu. Procure o esconderijo da Equipe Flare em Lumiose."))
      return false unless flags.equal?(local) && psychic_open? && !local.key?(FLARE_HOLO_SEEN) &&
                          flare_holo_exit_here?(event, map, actor)
      local[FLARE_HOLO_SEEN] = true
    ensure
      @flare_holo_active = false
    end
    true
  end

  def self.calm_mind(local)
    return false if local["anistar_tm04_received"] == true
    item = GameData::Item.try_get(:TM04)
    return false unless item && item.respond_to?(:move) && item.move == :CALMMIND
    unless pbReceiveItem(:TM04)
      pbMessage(_INTL("Olympia: Guarde espaço na mochila e volte pela sua MT."))
      return false
    end
    local["anistar_tm04_received"] = true
    true
  end

  def self.olympia
    local = flags
    return false unless local && arena_open? && defined?(BlueRegions)
    state = BlueKalosOpening.regional_state
    return false unless state && BlueRegions.known?(REGION) && BlueRegions.unlocked(state).include?(REGION) &&
                        state["achievements"].is_a?(Hash) && BlueRegions.info(REGION)["milestones"].include?(BADGE)
    badges = state["achievements"][REGION]
    return false unless badges.nil? || badges.is_a?(Array)
    if BlueRegions.local_achievements(state, REGION).include?(BADGE)
      return psychic_open? && calm_mind(local)
    end
    pbMessage(_INTL("Olympia: O seu caminho cruzou os sinais do observatório. Mostre o que aprendeu."))
    return false unless BlueKalosLaverreGym.native_win?(:BLUE_KALOS_OLYMPIA_LEADER, "Olympia") &&
                        flags.equal?(local) && BlueKalosOpening.regional_state.equal?(state) && arena_open?
    return false unless BlueRegions.award(state, REGION, BADGE) == true
    local["anistar_olympia_won"] = true
    pbMessage(_INTL("Olympia: Você conquistou a Insígnia Psíquica."))
    calm_mind(local)
    true
  end
end
