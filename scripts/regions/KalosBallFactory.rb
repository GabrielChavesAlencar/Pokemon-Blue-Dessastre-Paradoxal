# Opt-in factory crisis. No map installation, other-region state or route unlocking.
module BlueKalosBallFactory
  READY_FILE = "Data/blue-kalos-ball-factory-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_BALL_FACTORY_V1_READY".freeze
  SCIENTIST_EVENT = {
    celosia: [3402, "FLARE_CELOSIA", 7, 6].freeze,
    bryony: [3403, "FLARE_BRYONY", 17, 6].freeze
  }.freeze
  AUTHORED_SCIENTIST_PREFIX = "KALOS_FACTORY_".freeze
  ALLY_VARIANTS = {"CHESPIN" => 0, "FENNEKIN" => 1, "FROAKIE" => 2}.freeze
  PAIR_RECEIPT = "kalos_factory_scientist_pair_won".freeze
  PREFIX = "kalos_factory_".freeze
  GRUNTS = [:dock, :assembly, :packing, :dispatch].freeze
  TRAINERS = {
    dock: [:BLUE_KALOS_FACTORY_GRUNT_M, "Doca"],
    assembly: [:BLUE_KALOS_FACTORY_GRUNT_M, "Esteira"],
    packing: [:BLUE_KALOS_FACTORY_GRUNT_F, "Embalagem"],
    dispatch: [:BLUE_KALOS_FACTORY_GRUNT_F, "Expedicao"],
    admin: [:BLUE_KALOS_FACTORY_ADMIN, "Comando"],
    celosia: [:BLUE_KALOS_FACTORY_SCIENTIST, "Celosia"],
    bryony: [:BLUE_KALOS_FACTORY_SCIENTIST, "Bryony"]
  }.freeze
  REWARDS = {MASTERBALL: "master_ball_given", BIGNUGGET: "big_nugget_given"}.freeze

  def self.flags
    return nil unless defined?(BlueKalosLaverreGym)
    BlueKalosLaverreGym.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.factory_open?
    !!(flags && ready? && BlueKalosLaverreGym.gym_open? && BlueKalosLaverreGym.fairy_open?)
  end

  def self.won?(local, key)
    local[PREFIX + key.to_s + "_won"] == true
  end

  def self.office_open?
    local = flags
    !!(local && factory_open? && GRUNTS.all? { |key| won?(local, key) })
  end

  def self.combat_complete?
    local = flags
    !!(local && office_open? && [:admin, :celosia, :bryony].all? { |key| won?(local, key) })
  end

  # Later source can consult this proof without this lot opening any route.
  def self.factory_safe?
    local = flags
    !!(local && combat_complete? && local[PREFIX + "restored"] == true)
  end

  def self.factory_blocked
    return unless flags
    pbMessage(_INTL("A segurança só admite quem venceu Valerie e recebeu a Insígnia Fada em Kalos."))
  end

  def self.office_blocked
    local = flags
    return unless local
    return factory_blocked unless factory_open?
    count = GRUNTS.count { |key| won?(local, key) }
    pbMessage(_INTL("O escritório continua tomado. Recrutas vencidos na produção: {1}/{2}.", count, GRUNTS.size))
  end

  def self.district_sign
    return unless flags
    pbMessage(_INTL("Praça de Laverre. Clube e Centro Pokémon na praça; ginásio e fábrica ao norte. A passagem a leste continua fechada."))
  end

  def self.yard_status
    return unless factory_open?
    if factory_safe?
      pbMessage(_INTL("A presidência confirmou a retomada da fábrica. A saída para Laverre está livre."))
    else
      pbMessage(_INTL("Produção parada: a Equipe Flare tomou as máquinas. A saída ao sul leva de volta a Laverre."))
    end
  end

  def self.floor_status
    return unless factory_open?
    return yard_status if factory_safe?
    return office_blocked unless office_open?
    pbMessage(_INTL("A produção está livre dos recrutas. O último bloqueio está no escritório da presidência."))
  end

  def self.scientist_contact?(key, map, actor)
    return false unless SCIENTIST_EVENT.key?(key) && map && $game_map.equal?(map) &&
                        map.respond_to?(:events) && actor && $game_player.equal?(actor) &&
                        actor.respond_to?(:pbFacingEvent)
    id, name, x, y = SCIENTIST_EVENT.fetch(key)
    events = map.events
    event = events[id] if events.is_a?(Hash)
    !!(event && event.id == id && [name, AUTHORED_SCIENTIST_PREFIX + name].include?(event.name) &&
       event.map_id == map.map_id &&
       [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event))
  end

  def self.factory_ally(local, player)
    version = ALLY_VARIANTS[local["starter"]]
    return nil if version.nil? || !player || !player.respond_to?(:female?)
    player.female? ? [:BLUE_KALOS_FACTORY_ALLY_M, "Calem", version] :
                     [:BLUE_KALOS_FACTORY_ALLY_F, "Serena", version]
  end

  def self.pair_context?(local, key, map, actor, player, ally)
    flags.equal?(local) && office_open? && won?(local, :admin) &&
      SCIENTIST_EVENT.keys.none? { |stage| won?(local, stage) } && !local.key?(PAIR_RECEIPT) &&
      $player.equal?(player) && factory_ally(local, player) == ally &&
      scientist_contact?(key, map, actor)
  end

  def self.ally_registration?(native, ally)
    return false unless native.is_a?(Array) && [4, 5].include?(native.length)
    type, name, trainer_id, party, items = native
    return false unless type == ally[0] && name == ally[1] && trainer_id.is_a?(Integer) &&
                        party.is_a?(Array) && !party.empty? &&
                        party.all? { |pokemon| pokemon.is_a?(Pokemon) } &&
                        (native.length == 4 || items.is_a?(Array))
    authored = GameData::Trainer.get(*ally).pokemon
    return false unless party.length == authored.length
    party.zip(authored).all? do |actual, expected|
      actual.species == expected[:species] && actual.level == expected[:level] &&
        actual.form == (expected[:form] || 0) &&
        (expected[:gender].nil? || actual.gender == expected[:gender])
    end
  end

  # Stock double-battle send-out expects the partner's own back artwork.
  # Never substitute a different trainer or change the engine's animation policy.
  def self.ally_back_art_ready?(ally)
    return false unless defined?(GameData::TrainerType) &&
                        GameData::TrainerType.respond_to?(:back_sprite_filename)
    type = ally.fetch(0)
    GameData::TrainerType.back_sprite_filename(type) == "Graphics/Trainers/#{type}_back"
  end

  def self.pair_ready?(global, temp, ally)
    return false unless $PokemonGlobal.equal?(global) && global && global.respond_to?(:partner) &&
                        global.respond_to?(:partner=) && global.partner.nil? &&
                        global.respond_to?(:bicycle) && global.respond_to?(:surfing) &&
                        global.respond_to?(:diving) && !global.bicycle && !global.surfing && !global.diving &&
                        $game_temp.equal?(temp) && temp && temp.battle_rules.empty? &&
                        defined?(pbRegisterPartner) && defined?(pbDeregisterPartner) &&
                        defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        defined?(BattleCreationHelperMethods) && BattleCreationHelperMethods.respond_to?(:skip_battle?) &&
                        !BattleCreationHelperMethods.skip_battle? &&
                        defined?(Pokemon) && defined?(GameData::Trainer) &&
                        GameData::Trainer.respond_to?(:exists?) && GameData::Trainer.respond_to?(:get)
    ally_back_art_ready?(ally) && GameData::Trainer.exists?(*ally) &&
      SCIENTIST_EVENT.keys.all? { |stage| GameData::Trainer.exists?(*TRAINERS.fetch(stage), 0) }
  end

  def self.scientist_pair(local, key)
    return false if @scientist_pair_active
    map, actor, player, global, temp = $game_map, $game_player, $player, $PokemonGlobal, $game_temp
    ally = factory_ally(local, player)
    return false unless ally && pair_context?(local, key, map, actor, player, ally)
    unless pair_ready?(global, temp, ally)
      pbMessage(_INTL("O confronto em dupla ainda não está disponível. A saída da fábrica permanece livre."))
      return false
    end
    @scientist_pair_active = true
    begin
      return false unless pbConfirmMessage(_INTL("{1}: Eu ajudo você contra as duas cientistas. Vamos?", ally[1]))
      return false unless pair_context?(local, key, map, actor, player, ally) && pair_ready?(global, temp, ally)
      registered = nil
      owns_rules = false
      begin
        begin
          pbRegisterPartner(*ally)
        ensure
          # Registration is synchronous. Also capture partial writes if it raises.
          registered = global.partner
        end
        return false unless ally_registration?(registered, ally)
        return false unless $PokemonGlobal.equal?(global) && $game_temp.equal?(temp) &&
                            pair_context?(local, key, map, actor, player, ally) &&
                            temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
        owns_rules = true
        setBattleRule("double", "canlose", "cannotrun", "outcome", -1)
        outcome = TrainerBattle.start_core(TRAINERS.fetch(:celosia) + [0], TRAINERS.fetch(:bryony) + [0])
      rescue StandardError
        temp.clear_battle_rules if owns_rules && $game_temp.equal?(temp)
        raise
      ensure
        current = global.partner
        # Another system may have replaced the partner during the battle.
        if registered && current.equal?(registered)
          if $PokemonGlobal.equal?(global)
            pbDeregisterPartner
          else
            global.partner = nil
          end
        end
      end
      return false unless outcome == 1 && $PokemonGlobal.equal?(global) && global.partner.nil? &&
                          pair_context?(local, key, map, actor, player, ally)
      SCIENTIST_EVENT.keys.each { |stage| local[PREFIX + stage.to_s + "_won"] = true }
      local[PAIR_RECEIPT] = "#{ally[1]}:#{ally[2]}"
      pbMessage(_INTL("A equipe da fábrica pode sair do abrigo. Fale com a presidência para retomar a produção."))
      true
    ensure
      @scientist_pair_active = false
    end
  end

  def self.battle(key)
    local = flags
    info = TRAINERS[key]
    return false unless local && info && factory_open?
    if won?(local, key)
      pbMessage(_INTL("Este posto da Equipe Flare foi neutralizado."))
      return false
    end
    unless GRUNTS.include?(key)
      return office_blocked unless office_open?
      if key != :admin && !won?(local, :admin)
        pbMessage(_INTL("A administradora está protegendo a sala das cientistas."))
        return false
      end
    end
    if SCIENTIST_EVENT.key?(key)
      return false unless scientist_contact?(key, $game_map, $game_player)
      return scientist_pair(local, key) unless SCIENTIST_EVENT.keys.any? { |stage| won?(local, stage) }
      # A historical save with one scientist already cleared can finish its
      # remaining single. Do not award a new paired-battle receipt for it.
    end
    return false unless BlueKalosLaverreGym.native_win?(*info) && flags.equal?(local) && factory_open?
    local[PREFIX + key.to_s + "_won"] = true
    if combat_complete?
      pbMessage(_INTL("A equipe da fábrica pode sair do abrigo. Fale com a presidência para retomar a produção."))
    end
    true
  end

  def self.president_contact?(local, map, actor, player)
    return false unless local && flags.equal?(local) && factory_open? &&
                        map && $game_map.equal?(map) && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent) &&
                        player && $player.equal?(player)
    events = map.events
    event = events[3404] if events.is_a?(Hash)
    !!(event && event.id == 3404 && event.map_id == map.map_id &&
       ["PRESIDENCIA", "KALOS_FACTORY_PRESIDENCIA"].include?(event.name) &&
       [event.x, event.y] == [12, 4] && actor.pbFacingEvent(true).equal?(event))
  end

  def self.president
    return false if @president_active
    local, map, actor, player = flags, $game_map, $game_player, $player
    return false unless president_contact?(local, map, actor, player)
    unless combat_complete?
      pbMessage(_INTL("Presidente: A Flare ainda está ocupando o escritório. A produção não pode voltar."))
      return false
    end
    @president_active = true
    begin
      unless factory_safe?
        local[PREFIX + "restored"] = true
        pbMessage(_INTL("Presidente: A fábrica está segura. Vou retomar a produção e agradecer com dois presentes."))
      end
      given_now = false
      pending = false
      REWARDS.each do |item, receipt|
        key = PREFIX + receipt
        next if local[key] == true
        return given_now unless president_contact?(local, map, actor, player) && factory_safe?
        bag = $bag
        entry = GameData::Item.try_get(item) if defined?(GameData::Item)
        unless entry && entry.id == item && bag && bag.respond_to?(:quantity) && bag.respond_to?(:add_all)
          pending = true
          next
        end
        before = bag.quantity(item)
        unless before.is_a?(Integer) && before >= 0 && bag.add_all(item, 1)
          pending = true
          next
        end
        # Native add_all is synchronous and has no UI. Record the delivery before dialogue.
        return given_now unless $bag.equal?(bag) && bag.quantity(item) == before + 1 &&
                                president_contact?(local, map, actor, player) && factory_safe?
        local[key] = true
        given_now = true
        pbMessage(_INTL("Presidente: Você recebeu {1}.", entry.portion_name))
      end
      return given_now unless president_contact?(local, map, actor, player) && factory_safe?
      if pending
        pbMessage(_INTL("Presidente: O que não coube fica guardado aqui. Volte com espaço na mochila."))
      elsif !given_now
        pbMessage(_INTL("Presidente: A fábrica já voltou ao trabalho, e você recebeu os dois presentes."))
      end
      given_now
    ensure
      @president_active = false
    end
  end
end
