# First visit only. No Mega item, evolution permission, or global unlock.
module BlueKalosShalourTower
  READY_FILE = "Data/blue-kalos-shalour-tower-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_SHALOUR_TOWER_V1_READY".freeze
  RIVAL_PARTY = {"CHESPIN" => 0, "FENNEKIN" => 1, "FROAKIE" => 2}.freeze
  VISITOR_PARTY = 1
  RIVAL_WIN = "shalour_tower_rival_won".freeze
  RIVAL_CONTACT = [5152, 1602, "KALOS_TOWER_RIVAL", 11, 12].freeze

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

  def self.rival_contact
    progress, map, actor, player, temp = flags, $game_map, $game_player, $player, $game_temp
    return nil unless progress && map && map.respond_to?(:map_id) && map.respond_to?(:events) &&
                      actor && actor.respond_to?(:pbFacingEvent) && actor.respond_to?(:x) && actor.respond_to?(:y) &&
                      player && player.respond_to?(:female?) && temp && temp.respond_to?(:battle_rules)
    owner, id, name, x, y = RIVAL_CONTACT
    mid = map.map_id
    return nil unless mid.is_a?(Integer) && (mid == owner || mid.between?(1, 999))
    events = map.events
    return nil unless events.is_a?(Hash)
    event = events[id]
    return nil unless event && event.id == id && event.map_id == mid && event.name == name &&
                      [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event) &&
                      event.respond_to?(:list) && event.list.is_a?(Array)
    ops = event.list.map { |cmd| [cmd.code, cmd.parameters] }
    return nil unless ops == [[355, ["BlueKalosShalourTower.rival"]], [0, []]]
    [progress, map, actor, player, temp, event, [actor.x, actor.y, player.female?, progress["starter"]]]
  end

  def self.same_rival_contact?(before)
    current = rival_contact
    !!(current && current.last == before.last &&
       current[0...-1].zip(before[0...-1]).all? { |a, b| a.equal?(b) })
  end

  def self.rival
    return false if @rival_active
    contact = rival_contact
    return false unless contact && ready? && BlueKalosOpening.has_partner?
    progress, player, temp = contact.values_at(0, 3, 4)
    if progress[RIVAL_WIN] == true
      pbMessage(_INTL("Seu rival: Boa sorte contra Korrina!"))
      return false
    end
    return false unless temp.battle_rules.is_a?(Hash) && temp.battle_rules.empty? &&
                        !BattleCreationHelperMethods.skip_battle?
    kind, name = player.female? ? [:BLUE_KALOS_TOWER_RIVAL_M, "Calem"] :
                                 [:BLUE_KALOS_TOWER_RIVAL_F, "Serena"]
    version = RIVAL_PARTY.fetch(progress["starter"], VISITOR_PARTY)
    @rival_active = true
    begin
      pbMessage(_INTL("{1}: Vamos batalhar! Quero mostrar o quanto minha equipe cresceu.", name))
      return false unless same_rival_contact?(contact) && ready? && BlueKalosOpening.has_partner? &&
                          !BattleCreationHelperMethods.skip_battle? &&
                          temp.battle_rules.is_a?(Hash) && temp.battle_rules.empty? &&
                          progress[RIVAL_WIN] != true
      rules = temp.battle_rules
      setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
      own = rules.dup
      begin
        decision = TrainerBattle.start_core(kind, name, version)
      rescue StandardError
        if $game_temp.equal?(temp) && temp.battle_rules.equal?(rules)
          own.each { |key, value| rules.delete(key) if rules[key].equal?(value) }
        end
        raise
      end
      return false unless decision == 1 && same_rival_contact?(contact) && progress[RIVAL_WIN] != true
      progress[RIVAL_WIN] = true
      pbMessage(_INTL("Korrina: Encontre-me no ginásio de Shalour para o próximo desafio!"))
      true
    ensure
      @rival_active = false
    end
  end
end
