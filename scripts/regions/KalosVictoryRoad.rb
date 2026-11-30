# Badge gate and original Kalos rival; no League state or global travel.
module BlueKalosVictoryRoad
  READY_FILE = "Data/blue-kalos-victory-road-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_VICTORY_ROAD_V1_READY".freeze
  BADGES = %w[BUG CLIFF RUMBLE PLANT VOLTAGE FAIRY PSYCHIC ICEBERG].freeze
  VARIANTS = {"CHESPIN" => 0, "FENNEKIN" => 1, "FROAKIE" => 2}.freeze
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

  def self.native_win?(kind, name, version = 0)
    return false unless BlueKalosOpening.has_partner? && defined?(TrainerBattle) &&
                        TrainerBattle.respond_to?(:start_core) && defined?(BattleCreationHelperMethods) &&
                        BattleCreationHelperMethods.respond_to?(:skip_battle?) && $game_temp &&
                        $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    begin
      TrainerBattle.start_core(kind, name, version) == 1
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
  end

  def self.robbie
    local = flags
    return entry_blocked unless local && badges_ready?
    if local["kalos_victory_robbie_won"] == true
      pbMessage(_INTL("Robbie: Você já passou pela portaria. Boa caminhada."))
      return false
    end
    pbMessage(_INTL("Robbie: Reconheço suas oito insígnias. Mostre que está pronto para a trilha."))
    return false unless native_win?(:BLUE_KALOS_VICTORY_GATE, "Robbie") &&
                        flags.equal?(local) && badges_ready?
    local["kalos_victory_robbie_won"] = true
    pbMessage(_INTL("Robbie: Pode seguir pela estrada."))
    true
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

  def self.rival_reward(local)
    return false unless local && flags.equal?(local) && upper_open? &&
                        local["kalos_victory_rival_gift"] != true
    return false unless GameData::Item.try_get(:MAXREVIVE) && pbReceiveItem(:MAXREVIVE, 2)
    local["kalos_victory_rival_gift"] = true
    true
  end

  def self.rival
    local = flags
    return false unless local && entry_open? && $player.respond_to?(:female?)
    return rival_reward(local) if upper_open?
    return false if local["kalos_victory_rival_won"] == true
    version = VARIANTS[local["starter"]]
    if version.nil?
      pbMessage(_INTL("A partida ainda não tem registro de um Pokémon inicial de Kalos para este duelo."))
      return false
    end
    kind, name = $player.female? ? [:BLUE_KALOS_VICTORY_RIVAL_M, "Calem"] :
                                  [:BLUE_KALOS_VICTORY_RIVAL_F, "Serena"]
    pbMessage(_INTL("{1}: Chegamos longe. Que tal disputar mais uma batalha antes do mirante?", name))
    return false unless native_win?(kind, name, version) && flags.equal?(local) &&
                        entry_open? && VARIANTS[local["starter"]] == version
    local["kalos_victory_rival_variant"] = version
    local["kalos_victory_rival_won"] = true
    pbMessage(_INTL("{1}: Foi uma boa batalha. A trilha continua pelo alto.", name))
    rival_reward(local)
    true
  end
end
