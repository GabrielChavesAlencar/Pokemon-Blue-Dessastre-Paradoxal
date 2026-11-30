# No Fly or route unlock is faked; later routes can read the true Plant award.
module BlueKalosCoumarineGym
  REGION = "KALOS".freeze
  BADGE = "PLANT".freeze
  READY_FILE = "Data/blue-kalos-coumarine-gym-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_COUMARINE_GYM_V1_READY".freeze
  LATCHES = {west: "coumarine_trellis_west", east: "coumarine_trellis_east"}.freeze
  RANGERS = {
    chaise: [:BLUE_KALOS_COUMARINE_RANGER_M, "Chaise", "coumarine_chaise_won"],
    maurice: [:BLUE_KALOS_COUMARINE_RANGER_M, "Maurice", "coumarine_maurice_won"],
    brooke: [:BLUE_KALOS_COUMARINE_RANGER_F, "Brooke", "coumarine_brooke_won"],
    twiggy: [:BLUE_KALOS_COUMARINE_RANGER_F, "Twiggy", "coumarine_twiggy_won"]
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosCoumarineRail)
    BlueKalosCoumarineRail.flags
  end

  def self.ready?
    defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
      defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
      File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.gym_open?
    local = flags
    !!(local && local["coumarine_rival_won"] == true)
  end

  def self.gym_blocked
    return unless flags
    pbMessage(_INTL("Desafie seu rival em frente ao ginásio de Coumarine. A entrada só abre depois que você vencer."))
  end

  def self.canopy_open?
    local = flags
    !!(local && gym_open? && LATCHES.values.all? { |key| local[key] == true })
  end

  def self.canopy_blocked
    return unless flags
    pbMessage(_INTL("Para abrir a subida à copa, acione uma trava na trilha a oeste e a outra na trilha a leste."))
  end

  def self.guide
    return unless flags
    pbMessage(_INTL("Há uma trava da treliça em cada trilha. Depois de acionar as duas, siga pela subida ao norte para chegar à copa."))
  end

  def self.latch(side)
    local = flags
    key = LATCHES[side]
    return false unless local && gym_open? && ready? && key
    return false if local[key] == true
    local[key] = true
    pbMessage(canopy_open? ? _INTL("Os dois caminhos estão livres. A subida à copa abriu!") :
                             _INTL("A primeira trava abriu. Ainda falta a outra."))
    true
  end

  def self.native_win?(kind, name, version = 0)
    return false unless ready? && BlueKalosOpening.has_partner? && $game_temp &&
                        $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    begin
      TrainerBattle.start_core(kind, name, version) == 1
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
  end

  def self.rival
    local = flags
    return false unless local && ready? && $player && $player.respond_to?(:female?) &&
                        defined?(BlueKalosShalourTower)
    return false if local["coumarine_rival_won"] == true
    kind, name = $player.female? ? [:BLUE_KALOS_COUMARINE_RIVAL_M, "Calem"] :
                                  [:BLUE_KALOS_COUMARINE_RIVAL_F, "Serena"]
    version = BlueKalosShalourTower::RIVAL_PARTY.fetch(local["starter"], BlueKalosShalourTower::VISITOR_PARTY)
    pbMessage(_INTL("{1}: Vamos disputar outra batalha aqui, antes do ginásio!", name))
    return false unless native_win?(kind, name, version) && flags.equal?(local)
    local["coumarine_rival_won"] = true
    pbMessage(_INTL("{1}: Foi uma boa batalha. Ramos está lá dentro.", name))
    true
  end

  def self.ranger(key)
    local = flags
    info = RANGERS[key]
    return false unless local && info && gym_open?
    kind, name, win = info
    return false if local[win] == true
    return false unless native_win?(kind, name) && flags.equal?(local)
    local[win] = true
    true
  end

  def self.plant_open?
    local = flags
    state = BlueKalosOpening.regional_state
    !!(local && state && local["coumarine_ramos_won"] == true && defined?(BlueRegions) &&
      BlueRegions.known?(REGION) && BlueRegions.local_achievements(state, REGION).include?(BADGE))
  end

  def self.grass_knot(local)
    return false if local["coumarine_tm86_received"] == true
    tm = GameData::Item.try_get(:TM86)
    return false unless tm && tm.respond_to?(:move) && tm.move == :GRASSKNOT
    unless pbReceiveItem(:TM86)
      pbMessage(_INTL("Ramos: Volte quando houver espaço para a MT."))
      return false
    end
    local["coumarine_tm86_received"] = true
    true
  end

  def self.ramos
    local = flags
    return false unless local && canopy_open? && ready? && defined?(BlueRegions)
    state = BlueKalosOpening.regional_state
    return false unless state && BlueRegions.known?(REGION) && BlueRegions.unlocked(state).include?(REGION) &&
                        state["achievements"].is_a?(Hash) && BlueRegions.info(REGION)["milestones"].include?(BADGE)
    old = state["achievements"][REGION]
    return false unless old.nil? || old.is_a?(Array)
    if BlueRegions.local_achievements(state, REGION).include?(BADGE)
      return grass_knot(local) if plant_open? && local["coumarine_tm86_received"] != true
      return false
    end
    pbMessage(_INTL("Ramos: Vejamos como seus Pokémon cresceram nesta viagem."))
    return false unless native_win?(:BLUE_KALOS_RAMOS_LEADER, "Ramos") && flags.equal?(local) &&
                        BlueKalosOpening.regional_state.equal?(state)
    return false unless BlueRegions.award(state, REGION, BADGE) == true
    local["coumarine_ramos_won"] = true
    pbMessage(_INTL("Ramos: A Insígnia Planta é sua!"))
    grass_knot(local)
    true
  end
end
