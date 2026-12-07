# Static chamber encounter. This source is not auto-mounted.
module BlueKalosTerminus
  READY_FILE = "Data/blue-kalos-terminus-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_TERMINUS_V1_READY".freeze
  RECEIPT = "kalos_terminus_zygarde_v1".freeze
  LEVEL = 70
  PENDING = "encounter_pending_review".freeze
  SITE = [5149, 6001, "KALOS_TERMINUS_ZYGARDE", 13, 6].freeze

  def self.flags
    BlueKalosLeagueHall.flags if defined?(BlueKalosLeagueHall)
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE &&
      defined?(BlueKalosLeagueHall) && BlueKalosLeagueHall.ready? &&
      defined?(WildBattle) && WildBattle.respond_to?(:start_core) &&
      defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?)
  rescue IOError, SystemCallError
    false
  end

  def self.hall_valid?(local)
    # The regional archive can only be written after real Diantha + true team
    # snapshot. It persists across attempts; AZ is not a Terminus prerequisite.
    ready? && local && BlueKalosLeagueHall.archive(local)
  end

  def self.deep_open?
    !!hall_valid?(flags)
  end

  def self.entry_sign
    pbMessage(_INTL("A passagem ao norte leva à galeria. É possível voltar à Rota 18 pela saída sul."))
  end

  def self.deep_sign
    pbMessage(_INTL("A câmara profunda só abre depois de registrar a equipe vencedora no Hall regional."))
  end

  def self.deep_blocked
    pbMessage(_INTL("A câmara ainda está fechada. A saída para a Rota 18 permanece livre."))
  end

  def self.return_sign
    pbMessage(_INTL("O caminho ao sul leva de volta à galeria."))
  end

  def self.foe
    data = GameData::Species.try_get(:ZYGARDE)
    return nil unless data && data.form == 0 && data.form_name == "50% Forme"
    return nil unless GameData::Ability.try_get(:AURABREAK)
    index = data.abilities.index(:AURABREAK)
    return nil unless index && index <= 1
    pokemon = Pokemon.new(:ZYGARDE, LEVEL)
    pokemon.shiny = false
    pokemon.super_shiny = false
    pokemon.ability_index = index
    return nil unless pokemon.form_simple == 0 && pokemon.ability_id == :AURABREAK
    pokemon
  end

  def self.exact_contact?(local, hall, map, actor, player, storage, temp, npc)
    return false unless local && flags.equal?(local) && hall && hall_valid?(local).equal?(hall) &&
                        map && $game_map.equal?(map) && actor && $game_player.equal?(actor) &&
                        player && $player.equal?(player) && storage && $PokemonStorage.equal?(storage) &&
                        temp && $game_temp.equal?(temp) && npc && actor.respond_to?(:pbFacingEvent)
    id, slot, name, x, y = SITE
    events = map.events if map.respond_to?(:events)
    !!(map.map_id == id && events.is_a?(Hash) && events[slot].equal?(npc) &&
       npc.id == slot && npc.map_id == id && npc.name == name && [npc.x, npc.y] == [x, y] &&
       actor.pbFacingEvent(true).equal?(npc))
  end

  def self.retained?(pokemon, player, storage)
    return nil unless player.respond_to?(:party) && player.party.is_a?(Array) && storage.respond_to?(:boxes)
    boxes = storage.boxes
    return nil unless boxes.is_a?(Array) && boxes.all? { |box| box.respond_to?(:each) }
    count = player.party.count { |mon| mon.equal?(pokemon) }
    boxes.each { |box| box.each { |mon| count += 1 if mon.equal?(pokemon) } }
    count
  end

  def self.interact
    return false if @engaged
    local, map, actor, player, storage, temp = flags, $game_map, $game_player, $player, $PokemonStorage, $game_temp
    hall = hall_valid?(local)
    return deep_blocked unless hall
    events = map.events if map && map.respond_to?(:events)
    npc = events[SITE[1]] if events.is_a?(Hash)
    context = [local, hall, map, actor, player, storage, temp, npc]
    return false unless exact_contact?(*context)
    if local.key?(RECEIPT)
      case local[RECEIPT]
      when "caught"
        pbMessage(_INTL("O nicho está vazio. Zygarde já foi capturado nesta jornada."))
      when "ko_pending_policy"
        pbMessage(_INTL("Zygarde foi nocauteado. O nicho continua fechado para novos encontros."))
      else
        pbMessage(_INTL("O encontro anterior precisa ser conferido. A saída está livre; nenhum novo encontro foi iniciado."))
      end
      return false
    end
    unless BlueKalosOpening.has_partner? && temp.battle_rules.empty?
      pbMessage(_INTL("Volte com um Pokémon pronto para batalhar."))
      return false
    end
    return false if BattleCreationHelperMethods.skip_battle?
    @engaged = true
    begin
      return false unless pbConfirmMessage(_INTL("Você sente a presença de Zygarde. Quer se aproximar?"))
      return false unless exact_contact?(*context) && !local.key?(RECEIPT) &&
                          temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
      zygarde = foe
      unless zygarde && retained?(zygarde, player, storage) == 0
        pbMessage(_INTL("O encontro não está disponível nesta base. A saída continua livre."))
        return false
      end
      # Place a review lock before the native battle: even a save during
      # capture or a context change later cannot silently duplicate this foe.
      setBattleRule("single", "nopartner", "canRun", "canLose", "outcome", -1)
      local[RECEIPT] = PENDING
      decision = WildBattle.start_core(zygarde)
      return false unless exact_contact?(*context) && local[RECEIPT] == PENDING
      stored = retained?(zygarde, player, storage)
      if decision == 4 && stored == 1
        local[RECEIPT] = "caught"
        return true
      end
      if decision == 1 && stored == 0
        local[RECEIPT] = "ko_pending_policy"
        return true
      end
      if [2, 3, 5].include?(decision) && stored == 0
        local.delete(RECEIPT)
        pbMessage(_INTL("O encontro não foi concluído. Você pode sair pela galeria ao sul."))
      else
        pbMessage(_INTL("Não foi possível confirmar o resultado do encontro. A saída está livre."))
      end
      false
    rescue StandardError
      temp.clear_battle_rules if $game_temp.equal?(temp)
      raise
    ensure
      @engaged = false
    end
  end

  private_class_method :exact_contact?, :retained?
end
