# Glittering Cave's local story. Does not install hooks, project-wide
# variables or a Rhyhorn vehicle; a future installer owns readiness.
module BlueKalosGlittering
  READY_FILE = "Data/blue-kalos-glittering-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_GLITTERING_V1_READY".freeze
  GRUNT = :BLUE_KALOS_GLITTERING_FLARE
  GRUNT_F = :BLUE_KALOS_GLITTERING_FLARE_F
  ALLY_TYPES = [:BLUE_KALOS_GLITTERING_CA, :BLUE_KALOS_GLITTERING_SE].freeze
  ALLY_VERSIONS = {"CHESPIN" => 0, "FENNEKIN" => 1, "FROAKIE" => 2}.freeze
  PAIR_WIN = "glittering_flare_pair".freeze
  NATIVE_ALLY_WIN = "glittering_flare_native_ally".freeze
  FOSSILS = [:JAWFOSSIL, :SAILFOSSIL].freeze
  FOSSIL_SCIENTIST = [803, "KALOS_FOSSIL_SCIENTIST", 18, 5].freeze
  FOSSIL_WINS = %w[glittering_flare_entrance glittering_flare_lower glittering_flare_pair].freeze

  # These are event indices and tiles on the already-authored gallery, not MapIDs.
  GALLERY_FINDS = {
    :hard_stone => [810, "KALOS_GLITTERING_HARD_STONE", 6, 6, :HARDSTONE, "glittering_hard_stone"].freeze,
    :shadow_claw => [811, "KALOS_GLITTERING_SHADOW_CLAW", 25, 18, :TM65, "glittering_shadow_claw_tm"].freeze
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosAmbrette)
    BlueKalosAmbrette.flags
  end

  def self.ready?
    defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
      defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
      File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.ambrette_guide
    return false unless flags
    pbMessage(_INTL("O laboratório fica perto do aquário. A trilha leste, pela Rota 9, leva à Caverna Cintilante."))
    true
  end

  def self.ranger
    return false unless flags && defined?($player) && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Guarda: Quer recuperar seus Pokémon antes da caverna?"))
    $player.heal_party
    pbMessage(_INTL("Guarda: Siga pelo centro da galeria para chegar à escavação. Para voltar a Ambrette, saia pela Rota 9."))
    true
  end

  def self.gallery_find_here?(local, map, actor, data)
    return false unless local && flags.equal?(local) && map && $game_map.equal?(map) &&
                        map.respond_to?(:events) && actor && $game_player.equal?(actor) &&
                        actor.respond_to?(:pbFacingEvent)
    events = map.events
    return false unless events.is_a?(Hash)
    event_id, name, x, y = data
    event = events[event_id]
    !!(event && event.id == event_id && event.map_id == map.map_id &&
       event.name == name && [event.x, event.y] == [x, y] &&
       actor.pbFacingEvent(true).equal?(event))
  end

  def self.gallery_find_native?(id)
    return false unless defined?(GameData::Item)
    item = GameData::Item.try_get(id)
    return false unless item && item.id == id
    if id == :TM65
      return !!(item.is_TM? && item.move == :SHADOWCLAW &&
                defined?(GameData::Move) && GameData::Move.try_get(:SHADOWCLAW))
    end
    id == :HARDSTONE && item.can_hold? && !item.is_machine?
  end

  def self.gallery_find(key)
    return false if @gallery_find_active
    data = GALLERY_FINDS[key]
    local, map, actor, bag = flags, $game_map, $game_player, $bag
    return false unless data && bag && gallery_find_here?(local, map, actor, data)
    item, receipt = data[4], data[5]
    if local.key?(receipt)
      pbMessage(_INTL("Você já recolheu o achado deste desvio."))
      return false
    end
    return false unless gallery_find_native?(item)
    return false if item == :TM65 && bag.has?(item)
    @gallery_find_active = true
    begin
      quantity = bag.quantity(item)
      return false unless pbReceiveItem(item)
      return false unless flags.equal?(local) && $bag.equal?(bag) && !local.key?(receipt) &&
                          bag.quantity(item) == quantity + 1
      local[receipt] = true
    ensure
      @gallery_find_active = false
    end
    true
  end

  def self.deep_open?
    local = flags
    !!(local && local["glittering_flare_entrance"] == true)
  end

  def self.deep_blocked
    return unless flags
    pbMessage(_INTL("A entrada da escavação está bloqueada. Vença o recruta da Equipe Flare na galeria."))
  end

  def self.pair_event_here?(map, actor)
    return false unless map && $game_map.equal?(map) && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent)
    events = map.events
    return false unless events.is_a?(Hash)
    marker = events[802]
    !!(marker && marker.id == 802 && marker.map_id == map.map_id &&
       marker.name == "KALOS_FLARE_PAIR" && [marker.x, marker.y] == [17, 9] &&
       actor.pbFacingEvent(true).equal?(marker))
  end

  def self.ally_profile(local, player)
    return nil unless local && player && player.respond_to?(:female?)
    version = ALLY_VERSIONS[local["starter"]]
    return nil if version.nil?
    player.female? ? [ALLY_TYPES[0], "Calem", version] : [ALLY_TYPES[1], "Serena", version]
  end

  def self.ally_ready?(profile, global)
    return false unless profile && global && $PokemonGlobal.equal?(global) &&
                        global.respond_to?(:partner) && global.respond_to?(:partner=) &&
                        global.respond_to?(:bicycle) && global.respond_to?(:surfing) &&
                        global.respond_to?(:diving) && global.partner.nil? &&
                        !global.bicycle && !global.surfing && !global.diving &&
                        defined?(pbRegisterPartner) && defined?(pbDeregisterPartner) &&
                        defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) &&
                        $game_temp && $game_temp.battle_rules.empty? &&
                        !BattleCreationHelperMethods.skip_battle?
    GameData::Trainer.exists?(*profile) &&
      GameData::Trainer.exists?(GRUNT, "Recruta", 3) &&
      GameData::Trainer.exists?(GRUNT_F, "Recruta", 4)
  end

  def self.registered_ally?(registration, profile)
    # Essentials stores type, name, generated trainer ID, and party. The
    # Deluxe Battle Kit override keeps the same four slots and appends items.
    # The third slot is not the PBS version used to load this trainer.
    return false unless registration.is_a?(Array) && [4, 5].include?(registration.length)
    type, name, trainer_id, party, items = registration
    type == profile[0] && name == profile[1] && trainer_id.is_a?(Integer) &&
      party.is_a?(Array) && !party.empty? && party.all? { |member| member.is_a?(Pokemon) } &&
      (registration.length == 4 || items.is_a?(Array))
  end

  def self.pair_context?(local, map, actor, player, profile)
    flags.equal?(local) && ready? && $player.equal?(player) &&
      local["glittering_flare_entrance"] == true && local["glittering_flare_lower"] == true &&
      local[PAIR_WIN] != true && !local.key?(NATIVE_ALLY_WIN) &&
      pair_event_here?(map, actor) && ally_profile(local, player) == profile
  end

  def self.pair_battle(local)
    return false if @pair_active
    map, actor, player, global = $game_map, $game_player, $player, $PokemonGlobal
    profile = ally_profile(local, player)
    return false unless profile && pair_context?(local, map, actor, player, profile)
    unless ally_ready?(profile, global)
      pbMessage(_INTL("Ainda não dá para enfrentar os recrutas em dupla. A saída da caverna continua livre."))
      return false
    end
    @pair_active = true
    registered = nil
    begin
      return false unless pbConfirmMessage(_INTL("{1}: Vamos enfrentar os dois recrutas juntos?", profile[1]))
      return false unless pair_context?(local, map, actor, player, profile) && ally_ready?(profile, global)
      temp = $game_temp
      previous_partner = global.partner
      return false unless previous_partner.nil?
      rules_owned = false
      begin
        begin
          pbRegisterPartner(*profile)
        ensure
          # Capture the synchronous write even if it is malformed or the
          # registration raises after assignment. Validation is not ownership.
          registered = global.partner
        end
        return false unless registered_ally?(registered, profile)
        return false unless $PokemonGlobal.equal?(global) &&
                            pair_context?(local, map, actor, player, profile) &&
                            $game_temp.equal?(temp) && temp.battle_rules.empty? &&
                            !BattleCreationHelperMethods.skip_battle?
        rules_owned = true
        setBattleRule("double", "canlose", "cannotrun", "outcome", -1)
        outcome = TrainerBattle.start_core([GRUNT, "Recruta", 3], [GRUNT_F, "Recruta", 4])
      rescue StandardError
        temp.clear_battle_rules if rules_owned && $game_temp.equal?(temp)
        raise
      ensure
        current = global.partner
        # Never deregister a partner that existed beforehand or one replaced by another system.
        if !registered.equal?(previous_partner) && current.equal?(registered)
          if $PokemonGlobal.equal?(global)
            pbDeregisterPartner
          else
            global.partner = previous_partner
          end
        end
      end
      return false unless outcome == 1 && $PokemonGlobal.equal?(global) && global.partner.nil? &&
                          pair_context?(local, map, actor, player, profile)
      local[PAIR_WIN] = true
      local[NATIVE_ALLY_WIN] = "#{profile[1]}:#{profile[2]}"
      pbMessage(_INTL("Os últimos recrutas recuaram. Fale com o cientista na escavação para escolher um fóssil."))
    ensure
      @pair_active = false
    end
    true
  end

  def self.battle(stage)
    local = flags
    return false unless local && ready? && BlueKalosOpening.has_partner?
    setting = case stage
              when :entrance then ["glittering_flare_entrance", 1]
              when :lower then ["glittering_flare_lower", 2]
              when :pair then [PAIR_WIN, nil]
              end
    return false unless setting
    key, version = setting
    return false if local[key] == true
    if stage != :entrance && local["glittering_flare_entrance"] != true
      deep_blocked
      return false
    end
    if stage == :pair
      unless local["glittering_flare_lower"] == true
        pbMessage(_INTL("A Equipe Flare ainda controla a entrada desta sala."))
        return false
      end
      return pair_battle(local)
    end
    return false unless $game_temp && $game_temp.battle_rules.empty?
    return false if BattleCreationHelperMethods.skip_battle?
    setBattleRule("single", "nopartner", "cannotLose", "outcome", -1)
    begin
      outcome = TrainerBattle.start_core(stage == :lower ? GRUNT_F : GRUNT, "Recruta", version)
    rescue StandardError
      $game_temp.clear_battle_rules
      raise
    end
    return false unless outcome == 1 && flags.equal?(local)
    local[key] = true
    true
  end

  def self.fossil_source?(local, map, actor, bag)
    !!(bag && $bag.equal?(bag) && bag.respond_to?(:quantity) &&
       gallery_find_here?(local, map, actor, FOSSIL_SCIENTIST))
  end

  def self.fossil_offer?(local, map, actor, bag)
    fossil_source?(local, map, actor, bag) &&
      !local.key?("glittering_fossil") && FOSSIL_WINS.all? { |key| local[key] == true }
  end

  def self.scientist
    return false if @fossil_offer_active
    local, map, actor, bag = flags, $game_map, $game_player, $bag
    return false unless fossil_source?(local, map, actor, bag)
    unless FOSSIL_WINS.all? { |key| local[key] == true }
      pbMessage(_INTL("Cientista: A Equipe Flare ainda está na escavação."))
      return false
    end
    if local.key?("glittering_fossil")
      pbMessage(_INTL("Cientista: Volte pela Rota 9 e leve o fóssil ao laboratório de Ambrette. Deixe uma vaga na equipe para receber o Pokémon."))
      return false
    end
    @fossil_offer_active = true
    begin
      return false unless FOSSILS.all? { |id| GameData::Item.try_get(id) }
      choices = FOSSILS.map { |id| GameData::Item.get(id).name } << _INTL("Escolher depois")
      option = pbMessage(_INTL("Cientista: Obrigado pela ajuda. Qual fóssil você quer levar?"), choices, -1)
      return false unless option.is_a?(Integer) && option.between?(0, FOSSILS.length - 1)
      return false unless fossil_offer?(local, map, actor, bag)
      fossil = FOSSILS.fetch(option)
      return false unless pbConfirmMessage(_INTL("Escolher {1}?", GameData::Item.get(fossil).name))
      return false unless fossil_offer?(local, map, actor, bag)
      before = bag.quantity(fossil)
      return false unless pbReceiveItem(fossil) && bag.quantity(fossil) == before + 1
      # The awarded fossil belongs to the source bag and its originating
      # campaign record even if the reward message itself yields.
      local["glittering_fossil"] = fossil.to_s
      true
    ensure
      @fossil_offer_active = false
    end
  end
end
