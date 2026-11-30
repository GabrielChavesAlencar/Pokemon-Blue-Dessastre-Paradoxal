# Local Route 19/Snowbelle activity only; no campaign triggers.
module BlueKalosSnowbelleApproach
  READY_FILE = "Data/blue-kalos-snowbelle-approach-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_SNOWBELLE_APPROACH_V1_READY".freeze
  TRAINERS = {rosa: ["Rosa", "kalos_r19_rosa_won"], lina: ["Lina", "kalos_r19_lina_won"]}.freeze
  BRIDGE_FRIENDS = [[:BLUE_KALOS_R19_FRIEND_F, "Shauna", "r19_shauna_won"],
                    [:BLUE_KALOS_R19_FRIEND_M, "Tierno", "r19_tierno_won"],
                    [:BLUE_KALOS_R19_FRIEND_M, "Trevor", "r19_trevor_won"]].map(&:freeze).freeze
  SHAUNA_VARIANTS = {"CHESPIN" => 0, "FENNEKIN" => 1, "FROAKIE" => 2}.freeze
  WATERFALL_HMS = [:HM05, :HMWATERFALL, :HM07].freeze
  WATERFALL_RECEIPT = "kalos_final_waterfall_hm".freeze
  STOCK = [:ULTRABALL, :HYPERPOTION, :MAXPOTION, :ICEHEAL, :FULLHEAL, :REVIVE, :MAXREPEL].freeze

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.flags
    return nil unless ready? && defined?(BlueKalosCouriway)
    BlueKalosCouriway.flags
  end

  def self.couriway_post
    return BlueKalosCouriway.south_post unless flags
    pbMessage(_INTL("A passagem ao sul desce ao vale da Rota 19. A volta à estação fica ao norte."))
  end

  def self.marsh
    return unless flags
    pbMessage(_INTL("A Rota 19 desce por terrenos alagados. A passarela cruza o vale a oeste; não é necessário nadar."))
  end

  def self.bridge_contact?(local, map, actor)
    return false unless local && flags.equal?(local) && map && $game_map.equal?(map) &&
                        map.respond_to?(:events) && actor && $game_player.equal?(actor) &&
                        actor.respond_to?(:pbFacingEvent)
    events = map.events
    return false unless events.is_a?(Hash)
    marker = events[4604]
    !!(marker && marker.id == 4604 && marker.map_id == map.map_id && marker.name == "R19_BRIDGE_SIGN" &&
       [marker.x, marker.y] == [17, 16] && actor.pbFacingEvent(true).equal?(marker))
  end

  def self.bridge_next_stage(local, variant)
    BRIDGE_FRIENDS.each_with_index do |(_, _, receipt), step|
      expected = step == 0 ? variant : true
      next if local[receipt].eql?(expected)
      return :invalid if local.key?(receipt) ||
                         BRIDGE_FRIENDS.drop(step + 1).any? { |row| local.key?(row[2]) }
      return step
    end
    :gift
  end

  def self.bridge_context?(local, map, actor, player, variant, step)
    player && $player.equal?(player) && bridge_contact?(local, map, actor) &&
      SHAUNA_VARIANTS[local["starter"]] == variant && bridge_next_stage(local, variant) == step
  end

  def self.bridge_battle_ready?(kind, name, version)
    defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
      GameData::Trainer.exists?(kind, name, version) && defined?(TrainerBattle) &&
      TrainerBattle.respond_to?(:start_core) && defined?(BattleCreationHelperMethods) &&
      BattleCreationHelperMethods.respond_to?(:skip_battle?) && $game_temp &&
      $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
  end

  def self.bridge_continue(local, map, actor, player, variant, step)
    kind, name, receipt = BRIDGE_FRIENDS.fetch(step)
    version = step == 0 ? variant : 0
    return false unless bridge_battle_ready?(kind, name, version)
    return false unless pbConfirmMessage(_INTL("{1}: Que tal uma batalha antes de seguir para Snowbelle?", name))
    return false unless bridge_context?(local, map, actor, player, variant, step) &&
                        bridge_battle_ready?(kind, name, version)
    if step == 2
      pbMessage(_INTL("Trevor: Antes da batalha, vou recuperar sua equipe."))
      return false unless bridge_context?(local, map, actor, player, variant, step) &&
                          bridge_battle_ready?(kind, name, version)
      player.heal_party
    end
    # A lost friendly battle does not invoke the island's global blackout route.
    setBattleRule("single", "nopartner", "canlose", "cannotrun", "outcome", -1)
    begin
      outcome = TrainerBattle.start_core(kind, name, version)
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
    return false unless outcome == 1 && bridge_context?(local, map, actor, player, variant, step)
    local[receipt] = step == 0 ? variant : true
    if step < 2
      pbMessage(_INTL("Fale com o grupo quando quiser disputar a próxima batalha."))
      return true
    end
    bridge_waterfall(local, map, actor, player, variant, $bag)
    true
  end

  def self.waterfall_hm?(id)
    return false unless defined?(GameData::Item) && defined?(GameData::Move) &&
                        GameData::Move.try_get(:WATERFALL)
    item = GameData::Item.try_get(id)
    !!(item && item.id == id && item.is_HM? && item.move == :WATERFALL)
  end

  def self.bridge_waterfall(local, map, actor, player, variant, bag)
    return false unless bag && $bag.equal?(bag) && bridge_context?(local, map, actor, player, variant, :gift)
    return false if local["r19_waterfall_claimed"] == true
    previous = WATERFALL_HMS.find { |id| id.to_s == local[WATERFALL_RECEIPT] }
    owned = WATERFALL_HMS.find { |id| waterfall_hm?(id) && bag.has?(id) }
    if previous && !owned
      pbMessage(_INTL("Shauna: O registro da MO já existe. Procure a que você recebeu."))
      return false
    end
    return false if !previous && local.key?(WATERFALL_RECEIPT)
    chosen = owned || WATERFALL_HMS.find { |id| waterfall_hm?(id) }
    return false unless chosen
    pbMessage(_INTL("Shauna: Esta MO ensina Waterfall. Para usar o golpe fora de batalha, conquiste a Insígnia Iceberg."))
    return false unless $bag.equal?(bag) && bridge_context?(local, map, actor, player, variant, :gift) &&
                        waterfall_hm?(chosen) && local["r19_waterfall_claimed"] != true
    unless bag.has?(chosen)
      return false if WATERFALL_HMS.any? { |id| waterfall_hm?(id) && bag.has?(id) } || local.key?(WATERFALL_RECEIPT)
      return false unless pbReceiveItem(chosen)
    end
    return false unless bridge_context?(local, map, actor, player, variant, :gift) &&
                        $bag.equal?(bag) && bag.has?(chosen)
    local[WATERFALL_RECEIPT] = chosen.to_s
    local["r19_waterfall_claimed"] = true
    true
  end

  def self.bridge
    return false if @bridge_active
    local, map, actor, player = flags, $game_map, $game_player, $player
    return unless local
    pbMessage(_INTL("Snowbelle fica a oeste. Para voltar a Couriway, siga para leste e depois suba a trilha."))
    return false unless bridge_contact?(local, map, actor)
    variant = SHAUNA_VARIANTS[local["starter"]]
    return false if variant.nil?
    step = bridge_next_stage(local, variant)
    @bridge_active = true
    begin
      return bridge_continue(local, map, actor, player, variant, step) if step.is_a?(Integer) &&
                         bridge_context?(local, map, actor, player, variant, step)
      return bridge_waterfall(local, map, actor, player, variant, $bag) if step == :gift
    ensure
      @bridge_active = false
    end
    false
  end

  def self.square
    return unless flags
    pbMessage(_INTL("Praça de Inverno. O Centro Pokémon fica a noroeste; a Rota 19, a leste."))
  end

  def self.closed
    return unless flags
    pbMessage(_INTL("Esta trilha está fechada. A saída aberta da cidade fica a leste."))
  end

  def self.bulk_up
    local = flags
    return false unless local && local["snowbelle_tm08_received"] != true
    item = GameData::Item.try_get(:TM08)
    return false unless item && item.respond_to?(:move) && item.move == :BULKUP
    unless pbReceiveItem(:TM08)
      pbMessage(_INTL("Volte quando houver espaço na mochila."))
      return false
    end
    local["snowbelle_tm08_received"] = true
    true
  end

  def self.heal
    local = flags
    return false unless local && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Quer descansar seus Pokémon?")) && flags.equal?(local)
    $player.heal_party
    pbMessage(_INTL("Sua equipe está recuperada."))
    true
  end

  def self.pc
    return false unless flags && $PokemonStorage
    pbPokeCenterPC
    true
  end

  def self.mart
    return false unless flags && $bag
    stock = STOCK.select { |id| GameData::Item.try_get(id) }
    return false if stock.empty?
    pbPokemonMart(stock)
    true
  end

  def self.battle(key)
    local = flags
    info = TRAINERS[key]
    return false unless local && info && local[info[1]] != true && BlueKalosOpening.has_partner? &&
                        defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
                        $game_temp && $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
    name, receipt = info
    setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    begin
      outcome = TrainerBattle.start_core(:BLUE_KALOS_R19_RANGER, name, 0)
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
    return false unless outcome == 1 && flags.equal?(local)
    local[receipt] = true
    true
  end
end
