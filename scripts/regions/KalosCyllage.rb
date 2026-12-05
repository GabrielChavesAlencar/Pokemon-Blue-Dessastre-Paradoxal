# Kalos-only Cyllage callbacks; no global field move or checkpoint hooks.
module BlueKalosCyllage
  REGION = "KALOS".freeze
  BADGE = "CLIFF".freeze
  FARRIS_TRADE = "cyllage_farris_trade_completed".freeze
  DOWSING_MACHINE = :DOWSINGMACHINE
  DOWSING_RECEIPT = "r08_dowsing_machine_received".freeze
  READY_FILE = "Data/blue-kalos-cyllage-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_CYLLAGE_V1_READY".freeze
  GRANT = :BLUE_KALOS_GRANT
  GRANT_CONTACT = [5057, 905, "KALOS_LEADER_GRANT", 12, 3].freeze
  TRAINERS = {
    Didier: :BLUE_KALOS_CYLLAGE_ACE_M, Manon: :BLUE_KALOS_CYLLAGE_ACE_F,
    Craig: :BLUE_KALOS_CYLLAGE_HIKER, Bernard: :BLUE_KALOS_CYLLAGE_HIKER
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosGlittering)
    BlueKalosGlittering.flags
  end

  def self.coast_open?
    local = flags
    !!(local && %w[JAWFOSSIL SAILFOSSIL].include?(local["glittering_fossil"]) &&
      %w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].all? { |key| local[key] == true })
  end

  def self.coast_blocked
    return unless flags
    pbMessage(_INTL("A passagem para Cyllage só abre depois de falar com o cientista da Caverna Cintilante e receber um fóssil."))
  end

  def self.coast_contact?(local, map, actor)
    return false unless local && flags.equal?(local) &&
                        map && $game_map.equal?(map) && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent)
    events = map.events
    return false unless events.is_a?(Hash)
    contact = events[701]
    !!(contact && contact.id == 701 && contact.map_id == map.map_id &&
       contact.name == "KALOS_R08_COAST_SIGN" && [contact.x, contact.y] == [9, 5] &&
       actor.pbFacingEvent(true).equal?(contact))
  end

  def self.dowsing_machine_native?
    return false unless defined?(GameData::Item) && defined?(ItemHandlers) &&
                        ItemHandlers.respond_to?(:hasUseInFieldHandler)
    item = GameData::Item.try_get(DOWSING_MACHINE)
    !!(item && item.id == DOWSING_MACHINE && item.is_key_item? &&
       ItemHandlers.hasUseInFieldHandler(DOWSING_MACHINE))
  end

  def self.dowsing_offer?(local, map, actor, player, bag)
    coast_contact?(local, map, actor) && coast_open? && BlueKalosGlittering.ready? &&
      player && $player.equal?(player) && bag && $bag.equal?(bag) &&
      !local.key?(DOWSING_RECEIPT) && dowsing_machine_native? && !bag.has?(DOWSING_MACHINE)
  end

  def self.offer_dowsing_machine(local, map, actor, player, bag)
    return false if @dowsing_dialog || !dowsing_offer?(local, map, actor, player, bag)
    @dowsing_dialog = true
    begin
      name = GameData::Item.get(DOWSING_MACHINE).name
      return false unless pbConfirmMessage(_INTL("Quer levar o {1}? Ele indica objetos escondidos por perto.", name))
      return false unless dowsing_offer?(local, map, actor, player, bag)
      return false unless pbReceiveItem(DOWSING_MACHINE)
      return false unless flags.equal?(local) && $player.equal?(player) && $bag.equal?(bag) &&
                          bag.has?(DOWSING_MACHINE) && !local.key?(DOWSING_RECEIPT)
      local[DOWSING_RECEIPT] = true
    ensure
      @dowsing_dialog = false
    end
    true
  end

  def self.coast_sign
    return if @dowsing_dialog
    local = flags
    return unless local
    map, actor, player, bag = $game_map, $game_player, $player, $bag
    if coast_open?
      pbMessage(_INTL("Cyllage fica ao norte. Para voltar a Ambrette, entre pelo aquário ao sul."))
      if coast_contact?(local, map, actor) && coast_open?
        pbMessage(_INTL("Moradora: Encontrei meu fóssil. A passagem pela praia está livre."))
        offer_dowsing_machine(local, map, actor, player, bag)
      end
    else
      if coast_contact?(local, map, actor)
        pbMessage(_INTL("Moradora: Perdi um fóssil na praia. Ainda estou procurando por ele."))
      end
      coast_blocked if flags.equal?(local) && !coast_open?
    end
  end

  def self.town_guide
    return unless coast_open?
    pbMessage(_INTL("A trilha na encosta leva ao ginásio de Grant. O Centro Pokémon fica ao pé da subida."))
  end

  def self.center
    return false if @trade_active
    player = $player
    local = flags
    return false unless local && coast_open? && player && !player.party.empty?
    map, actor = $game_map, $game_player
    if trade_context?(local, player, map, actor)
      choices = [_INTL("Descansar a equipe"), _INTL("Trocar com Farris"), _INTL("Voltar")]
      result = pbMessage(_INTL("Centro Pokémon de Cyllage"), choices, -1)
      return trade_with_farris(local, player, map, actor) if result == 1
      return false unless result == 0
    end
    return false unless pbConfirmMessage(_INTL("Enfermeira: Descansar seus Pokémon?"))
    return false unless flags.equal?(local) && coast_open? && $player.equal?(player) && !player.party.empty?
    player.heal_party
    # Native healing only; regional blackout is not wired for Kalos here.
    pbMessage(_INTL("Seus Pokémon recuperaram toda a energia."))
    true
  end

  def self.trade_context?(local, player, map, actor)
    return false unless local && flags.equal?(local) && coast_open? && battle_ready? &&
                        !local.key?(FARRIS_TRADE) && defined?(pbStartTrade) &&
                        player && $player.equal?(player) && map && $game_map.equal?(map) &&
                        actor && $game_player.equal?(actor) && map.respond_to?(:events)
    return false unless defined?(GameData::Species) && defined?(GameData::Nature) &&
                        defined?(GameData::Ability) && GameData::Species.try_get(:LUVDISC) &&
                        GameData::Nature.try_get(:IMPISH) && GameData::Ability.try_get(:ROCKHEAD)
    steelix = GameData::Species.try_get(:STEELIX)
    return false unless steelix && steelix.species == :STEELIX && steelix.form == 0 &&
                        steelix.abilities.first == :ROCKHEAD
    events = map.events
    return false unless events.is_a?(Hash)
    desk = events[901]
    !!(desk && desk.id == 901 && desk.map_id == map.map_id &&
       desk.name == "KALOS_CYLLAGE_NURSE" && [desk.x, desk.y] == [7, 4] &&
       actor.pbFacingEvent(true).equal?(desk))
  end

  def self.trade_luvdisc?(mon)
    !!(mon && mon.isSpecies?(:LUVDISC) && !mon.egg? && !mon.shadowPokemon? &&
       !mon.cannot_store && !mon.item_id && !mon.mail &&
       !(defined?(BlueRegionalPolicy) && BlueRegionalPolicy.restricted?(mon)))
  end

  def self.farris_steelix
    mon = Pokemon.new(:STEELIX, 20)
    mon.gender = 1
    mon.nature = :IMPISH
    mon.ability_index = 0
    mon.shiny = false
    mon.super_shiny = false
    mon.iv[:DEFENSE] = 31
    mon.calc_stats
    return nil unless mon.female? && mon.form == 0 && mon.nature_id == :IMPISH &&
                      mon.ability_id == :ROCKHEAD && mon.iv[:DEFENSE] == 31 &&
                      !mon.item_id && !mon.shiny?
    return nil if defined?(BlueRegionalPolicy) && BlueRegionalPolicy.restricted?(mon)
    mon
  end

  def self.trade_with_farris(local, player, map, actor)
    return false if @trade_active || !trade_context?(local, player, map, actor)
    party = player.party
    candidates = party.each_with_index.select { |mon, _| trade_luvdisc?(mon) }
    if candidates.empty?
      pbMessage(_INTL("Farris: Troco meu Steelix por um Luvdisc apto que não esteja segurando um item."))
      return false
    end
    @trade_active = true
    begin
      labels = candidates.map { |mon, _| _INTL("{1} (Nv. {2})", mon.name, mon.level) }
      choice = pbMessage(_INTL("Farris: Qual Luvdisc você quer trocar pelo meu Steelix?"),
                         labels + [_INTL("Voltar")], -1)
      return false unless choice.is_a?(Integer) && choice.between?(0, candidates.length - 1)
      mon, index = candidates.fetch(choice)
      return false unless pbConfirmMessage(_INTL("Trocar {1} pelo Steelix de Farris? Seu Luvdisc será entregue a ele.", mon.name))
      return false unless trade_context?(local, player, map, actor) && player.party.equal?(party) &&
                          party[index].equal?(mon) && trade_luvdisc?(mon)
      steelix = farris_steelix
      return false unless steelix
      pbStartTrade(index, steelix, "Thumper", "Farris", 0)
      return false unless $player.equal?(player) && flags.equal?(local) && player.party.equal?(party) &&
                          party[index].equal?(steelix) && !local.key?(FARRIS_TRADE)
      local[FARRIS_TRADE] = true
      true
    ensure
      @trade_active = false
    end
  end

  def self.battle_ready?
    defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
      defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
      File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.battle(kind, name)
    return false unless battle_ready? && BlueKalosOpening.has_partner?
    return false unless $game_temp && $game_temp.battle_rules.empty?
    return false if BattleCreationHelperMethods.skip_battle?
    setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    begin
      TrainerBattle.start_core(kind, name, 0) == 1
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
  end

  def self.trainer(key)
    local = flags
    return false unless local && coast_open? && TRAINERS.key?(key)
    records = local["cyllage_trainer_wins"]
    return false unless records.nil? || records.is_a?(Hash)
    return false if records && records[key.to_s] == true
    return false unless battle(TRAINERS.fetch(key), key.to_s) && flags.equal?(local)
    local["cyllage_trainer_wins"] ||= {}
    local["cyllage_trainer_wins"][key.to_s] = true
    true
  end

  def self.grant_contact
    local, map, actor, player = flags, $game_map, $game_player, $player
    return nil unless local && coast_open? && map && map.respond_to?(:map_id) && map.respond_to?(:events) &&
                      actor && actor.respond_to?(:pbFacingEvent) && actor.respond_to?(:x) && actor.respond_to?(:y) &&
                      player && defined?(BlueRegions)
    owner, id, name, x, y = GRANT_CONTACT
    mid = map.map_id
    return nil unless mid.is_a?(Integer) && (mid == owner || mid.between?(1, 999))
    events = map.events
    return nil unless events.is_a?(Hash)
    event = events[id]
    return nil unless event && event.id == id && event.map_id == mid && event.name == name &&
                      [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event) &&
                      event.respond_to?(:list) && event.list.is_a?(Array)
    ops = event.list.map { |cmd| [cmd.code, cmd.parameters] }
    return nil unless ops == [[355, ["BlueKalosCyllage.grant"]], [0, []]]
    state = BlueKalosOpening.regional_state
    return nil unless state && BlueRegions.known?(REGION) && BlueRegions.unlocked(state).include?(REGION) &&
                      state["achievements"].is_a?(Hash) && BlueRegions.info(REGION)["milestones"].include?(BADGE)
    old = state["achievements"][REGION]
    return nil unless old.nil? || old.is_a?(Array)
    [local, map, actor, player, event, state, $bag, [actor.x, actor.y]]
  end

  def self.same_grant_contact?(before)
    current = grant_contact
    !!(current && current.last == before.last &&
       current[0...-1].zip(before[0...-1]).all? { |a, b| a.equal?(b) })
  end

  def self.rock_tomb(contact)
    local, state, bag = contact.values_at(0, 5, 6)
    return false unless same_grant_contact?(contact) && local["cyllage_grant_won"] == true &&
                        !local.key?("cyllage_tm39_received") &&
                        BlueRegions.local_achievements(state, REGION).include?(BADGE) &&
                        bag && bag.respond_to?(:quantity)
    tm = GameData::Item.try_get(:TM39)
    unless tm && tm.respond_to?(:move) && tm.id == :TM39 && tm.move == :ROCKTOMB
      pbMessage(_INTL("A MT de Rock Tomb ainda não está disponível nesta edição."))
      return false
    end
    return false unless bag.quantity(:TM39) == 0
    unless pbReceiveItem(:TM39)
      pbMessage(_INTL("Grant: Volte quando houver espaço para receber a MT."))
      return false
    end
    return false unless same_grant_contact?(contact) && !local.key?("cyllage_tm39_received") &&
                        bag.quantity(:TM39) == 1
    local["cyllage_tm39_received"] = true
    true
  end

  def self.grant
    return false if @grant_active
    contact = grant_contact
    return false unless contact
    local, state = contact.values_at(0, 5)
    @grant_active = true
    begin
      if BlueRegions.local_achievements(state, REGION).include?(BADGE)
        return rock_tomb(contact) if local["cyllage_grant_won"] == true && !local.key?("cyllage_tm39_received")
        pbMessage(_INTL("Grant: A Insígnia Penhasco já marca sua vitória."))
        return false
      end
      pbMessage(_INTL("Grant: Vamos ver até onde você chegou na escalada!"))
      return false unless same_grant_contact?(contact) && battle(GRANT, "Grant") &&
                          same_grant_contact?(contact)
      return false unless BlueRegions.award(state, REGION, BADGE) == true
      local["cyllage_grant_won"] = true
      pbMessage(_INTL("Grant: Você conquistou a Insígnia Penhasco!"))
      rock_tomb(contact)
      true
    ensure
      @grant_active = false
    end
  end
end
