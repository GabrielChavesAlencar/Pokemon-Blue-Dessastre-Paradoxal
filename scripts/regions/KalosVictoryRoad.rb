# Badge gate and original Kalos rival; no League state or global travel.
module BlueKalosVictoryRoad
  READY_FILE = "Data/blue-kalos-victory-road-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_VICTORY_ROAD_V1_READY".freeze
  BADGES = %w[BUG CLIFF RUMBLE PLANT VOLTAGE FAIRY PSYCHIC ICEBERG].freeze
  VARIANTS = {"CHESPIN" => 0, "FENNEKIN" => 1, "FROAKIE" => 2}.freeze
  ROBBIE_GATE = [5001, "VICTORY_PORTICO_ROBBIE", 14, 8].freeze
  ACES = {alba: [:BLUE_KALOS_VICTORY_ACE_F, "Alba"], raul: [:BLUE_KALOS_VICTORY_ACE_M, "Raul"]}.freeze

  def self.flags
    BlueKalosFinalRoutes.flags if defined?(BlueKalosFinalRoutes)
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.badges_ready?
    local = flags
    state = BlueKalosOpening.regional_state if local
    return false unless ready? && state && BlueKalosFinalRoutes.open? && defined?(BlueRegions) &&
                        BlueRegions.known?("KALOS") && BlueRegions.unlocked(state).include?("KALOS")
    owned = BlueRegions.local_achievements(state, "KALOS")
    BADGES.all? { |badge| owned.include?(badge) }
  end

  def self.entry_open?
    local = flags
    !!(local && badges_ready? && local["kalos_victory_robbie_won"] == true)
  end

  def self.upper_open?
    local = flags
    version = VARIANTS[local["starter"]] if local
    !!(entry_open? && version && local["kalos_victory_rival_variant"] == version &&
      local["kalos_victory_rival_won"] == true)
  end

  def self.entry_blocked
    return unless flags
    if badges_ready?
      pbMessage(_INTL("O treinador da portaria ainda não liberou a Estrada da Vitória. Fale com Robbie."))
    else
      pbMessage(_INTL("Só entram treinadores com as oito insígnias de Kalos e a vitória comprovada sobre Wulfric."))
    end
  end

  def self.upper_blocked
    return unless flags
    pbMessage(_INTL("Encontre seu rival no terraço e vença a batalha antes de seguir pela galeria alta."))
  end

  def self.portico_post
    return unless flags
    pbMessage(_INTL("Estrada da Vitória ao norte. Rota 21 ao sul, Rota 22 a leste."))
  end

  def self.entrance_post
    return unless flags
    pbMessage(_INTL("Siga o corredor seco para o terraço. A volta ao pórtico fica ao sul."))
  end

  def self.terrace_post
    return unless flags
    pbMessage(_INTL("O terraço é uma parada de descanso. Seu rival está a nordeste."))
  end

  def self.summit_post
    return unless flags
    pbMessage(_INTL("Este é o fim da trilha aberta. A passagem da Liga continua fechada."))
  end

  def self.native_win?(kind, name, version = 0, local_retry: false)
    temp = $game_temp
    return false unless BlueKalosOpening.has_partner? && defined?(TrainerBattle) &&
                        TrainerBattle.respond_to?(:start_core) && defined?(BattleCreationHelperMethods) &&
                        BattleCreationHelperMethods.respond_to?(:skip_battle?) && temp &&
                        temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    if local_retry
      global = $PokemonGlobal
      return false unless global && global.respond_to?(:partner)
      # Native after_battle heals with ANY registered partner, even nopartner.
      if global.partner
        pbMessage(_INTL("Robbie: Encerre seu acompanhamento antes da prova da portaria."))
        return false
      end
    end
    begin
      if local_retry
        # Essential's native loss/draw recovery keeps the player at the gate
        # instead of calling pbStartOver on an old or unavailable checkpoint.
        setBattleRule("single", "nopartner", "canlose", "cannotrun", "outcome", -1)
      else
        setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
      end
      result = TrainerBattle.start_core(kind, name, version)
      return false if local_retry && (!$PokemonGlobal.equal?(global) || global.partner || !$game_temp.equal?(temp))
      result == 1
    rescue StandardError
      temp.clear_battle_rules if $game_temp.equal?(temp)
      raise
    end
  end

  def self.robbie_contact?(local, map, actor, player)
    return false unless local && flags.equal?(local) && badges_ready? && player &&
                        $player.equal?(player) && map && $game_map.equal?(map) &&
                        map.respond_to?(:events) && actor && $game_player.equal?(actor) &&
                        actor.respond_to?(:pbFacingEvent)
    events = map.events
    return false unless events.is_a?(Hash)
    id, name, x, y = ROBBIE_GATE
    event = events[id]
    !!(event && event.id == id && event.name == name && event.map_id == map.map_id &&
       [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event))
  end

  def self.robbie
    return false if @robbie_active
    local, map, actor, player = flags, $game_map, $game_player, $player
    return entry_blocked unless local && badges_ready?
    return false unless robbie_contact?(local, map, actor, player)
    if local["kalos_victory_robbie_won"] == true
      pbMessage(_INTL("Robbie: Você já passou pela portaria. Boa caminhada."))
      return false
    end
    @robbie_active = true
    begin
      pbMessage(_INTL("Robbie: Reconheço suas oito insígnias. Mostre que está pronto para a trilha."))
      return false unless robbie_contact?(local, map, actor, player) &&
                          local["kalos_victory_robbie_won"] != true
      return false unless native_win?(:BLUE_KALOS_VICTORY_GATE, "Robbie", local_retry: true) &&
                          robbie_contact?(local, map, actor, player) &&
                          local["kalos_victory_robbie_won"] != true
      local["kalos_victory_robbie_won"] = true
      pbMessage(_INTL("Robbie: Pode seguir pela estrada."))
      true
    ensure
      @robbie_active = false
    end
  end

  def self.ace(key)
    local = flags
    info = ACES[key]
    return false unless local && info && entry_open? && (key != :raul || upper_open?)
    receipt = "kalos_victory_ace_" + key.to_s + "_won"
    return false if local[receipt] == true
    return false unless native_win?(*info) && flags.equal?(local) && entry_open? &&
                        (key != :raul || upper_open?)
    local[receipt] = true
    true
  end

  def self.heal
    local = flags
    return false unless local && entry_open? && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Quer que eu cuide da sua equipe?")) && flags.equal?(local) && entry_open?
    $player.heal_party
    pbMessage(_INTL("Sua equipe está recuperada."))
    true
  end

  def self.rival_contact?(local, map, actor, player)
    return false unless local && flags.equal?(local) && entry_open? &&
                        player && $player.equal?(player) && map && $game_map.equal?(map) &&
                        map.respond_to?(:events) && actor && $game_player.equal?(actor) &&
                        actor.respond_to?(:pbFacingEvent)
    events = map.events
    event = events[5002] if events.is_a?(Hash)
    !!(event && event.id == 5002 && event.name == "VICTORY_RIVAL" && event.map_id == map.map_id &&
       [event.x, event.y] == [19, 8] && actor.pbFacingEvent(true).equal?(event))
  end

  def self.rival_reward(local, map, actor, player)
    key = "kalos_victory_rival_gift"
    return false unless rival_contact?(local, map, actor, player) && upper_open? && !local.key?(key)
    bag = $bag
    return false unless bag && bag.respond_to?(:add_all) && bag.respond_to?(:quantity) &&
                        defined?(GameData::Item)
    item = GameData::Item.try_get(:MAXREVIVE)
    return false unless item && item.id == :MAXREVIVE
    before = bag.quantity(item.id)
    return false unless before.is_a?(Integer) && before >= 0
    # pbReceiveItem(…, 2) can write a partial amount before returning false.
    # Native add_all preflights both units and performs no message/UI update.
    if !bag.add_all(item.id, 2)
      pbMessage(_INTL("Seu rival: Abra espaço para os dois itens e volte falar comigo."))
      return false
    end
    return false unless bag.quantity(item.id) == before + 2 && $bag.equal?(bag) &&
                        rival_contact?(local, map, actor, player) && upper_open? && !local.key?(key)
    local[key] = true
    pbMessage(_INTL("Seu rival entregou 2 {1}.", item.portion_name_plural))
    true
  end

  def self.rival
    return false if @rival_active
    local, map, actor, player = flags, $game_map, $game_player, $player
    return false unless rival_contact?(local, map, actor, player) && player.respond_to?(:female?)
    @rival_active = true
    begin
      return rival_reward(local, map, actor, player) if upper_open?
      return false if local["kalos_victory_rival_won"] == true
      version = VARIANTS[local["starter"]]
      if version.nil?
        pbMessage(_INTL("A partida ainda não tem registro de um Pokémon inicial de Kalos para este duelo."))
        return false
      end
      kind, name = player.female? ? [:BLUE_KALOS_VICTORY_RIVAL_M, "Calem"] :
                                    [:BLUE_KALOS_VICTORY_RIVAL_F, "Serena"]
      pbMessage(_INTL("{1}: Chegamos longe. Que tal disputar mais uma batalha antes do mirante?", name))
      return false unless rival_contact?(local, map, actor, player) && VARIANTS[local["starter"]] == version &&
                          local["kalos_victory_rival_won"] != true
      return false unless native_win?(kind, name, version) && rival_contact?(local, map, actor, player) &&
                          VARIANTS[local["starter"]] == version && local["kalos_victory_rival_won"] != true
      local["kalos_victory_rival_variant"] = version
      local["kalos_victory_rival_won"] = true
      pbMessage(_INTL("{1}: Foi uma boa batalha. A trilha continua pelo alto.", name))
      rival_reward(local, map, actor, player)
      true
    ensure
      @rival_active = false
    end
  end
end
