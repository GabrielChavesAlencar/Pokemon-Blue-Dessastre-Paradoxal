# First visit only. No Mega item, evolution permission, or global unlock.
module BlueKalosShalourTower
  READY_FILE = "Data/blue-kalos-shalour-tower-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_SHALOUR_TOWER_V1_READY".freeze
  RIVAL_PARTY = {"CHESPIN" => 0, "FENNEKIN" => 1, "FROAKIE" => 2}.freeze
  VISITOR_PARTY = 1
  RIVAL_WIN = "shalour_tower_rival_won".freeze

  def self.flags
    return nil unless defined?(BlueKalosReflection)
    BlueKalosReflection.flags
  end

  # The gym reads this; talking to Gurkinn or Korrina never grants access.
  def self.gym_open?
    local = flags
    !!(local && local[RIVAL_WIN] == true)
  end

  def self.ready?
    defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
      defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
      File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.promenade_sign
    return unless flags
    pbMessage(_INTL("Torre Mestra, ao norte. A praça de Shalour fica ao sul."))
  end

  def self.guru
    return unless flags
    if gym_open?
      pbMessage(_INTL("Gurkinn: Você venceu seu rival. Agora procure Korrina no ginásio de Shalour."))
    else
      pbMessage(_INTL("Gurkinn: A Mega Evolução nasce do vínculo entre treinador e Pokémon. Antes de prosseguir, desafie seu rival nesta sala."))
    end
  end

  def self.korrina
    return unless flags
    if gym_open?
      pbMessage(_INTL("Korrina: Você mostrou o que sua equipe é capaz de fazer. Pode me desafiar no ginásio!"))
    else
      pbMessage(_INTL("Korrina: Quero ver primeiro como você se sai contra seu rival."))
    end
  end

  def self.upper_sign
    return unless flags
    pbMessage(_INTL("A escada para os andares superiores continua fechada."))
  end

  def self.rival
    progress = flags
    return false unless progress && ready? && BlueKalosOpening.has_partner?
    if progress[RIVAL_WIN] == true
      pbMessage(_INTL("Seu rival: Boa sorte contra Korrina!"))
      return false
    end
    return false unless $player.respond_to?(:female?) && $game_temp &&
                        $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    kind, name = $player.female? ? [:BLUE_KALOS_TOWER_RIVAL_M, "Calem"] :
                                  [:BLUE_KALOS_TOWER_RIVAL_F, "Serena"]
    version = RIVAL_PARTY.fetch(progress["starter"], VISITOR_PARTY)
    pbMessage(_INTL("{1}: Vamos batalhar! Quero mostrar o quanto minha equipe cresceu.", name))
    return false if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
    setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    begin
      decision = TrainerBattle.start_core(kind, name, version)
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
    return false unless decision == 1 && flags.equal?(progress)
    progress[RIVAL_WIN] = true
    pbMessage(_INTL("Korrina: Encontre-me no ginásio de Shalour para o próximo desafio!"))
    true
  end
end
