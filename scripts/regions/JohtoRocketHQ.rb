# Author-owned HQ only: no legacy entrance/debrief flags, later HM, Ice Gym or radio.
module BlueJohtoRocketHQ
  CITY = 608
  KEY = "mahogany_rocket_hq_authored_v1".freeze
  TAG = :@blue_johto_hq_electrode_origin_v1
  BOOL = %w[entered west east alarm security passwords petrel lance ariana bank clear].freeze
  INTERIOR = %w[guide west east alarm security gate passwords petrel lance ariana bank generator electrode1 electrode2 electrode3].freeze
  GRUNT = :BLUE_JOHTO_HQ_GRUNT_AUTH
  PETREL = :BLUE_JOHTO_HQ_PETREL_AUTH
  ARIANA = :BLUE_JOHTO_HQ_ARIANA_AUTH
  LANCE = :BLUE_JOHTO_HQ_LANCE_AUTH
  TRAINERS = {west: [GRUNT, "Vigia do Oeste"], east: [GRUNT, "Vigia do Leste"],
              alarm: [GRUNT, "Patrulha"], petrel: [PETREL, "Petrel"]}.freeze
  PREFIX = "JH_J14_ROCKET_HQ_".freeze

  def self.register(rooms, events, landings)
    return false unless rooms.is_a?(Array) && rooms.uniq.size == 4 && rooms.length == 4 &&
                        rooms.all? { |id| id.is_a?(Integer) && (1..999).cover?(id) && !(600..699).cover?(id) }
    return false unless events.is_a?(Hash) && events.keys.sort == INTERIOR.sort &&
                        events.values.all? { |id| id.is_a?(Integer) && id.positive? }
    return false unless landings.is_a?(Array) && landings.size == 4 && landings.all? { |spot|
      spot.is_a?(Array) && spot.size == 2 && spot.all? { |v| v.is_a?(Integer) && v >= 0 }
    }
    return false unless defined?(BlueJohtoRedGyarados) && defined?(EventHandlers) &&
                        EventHandlers.respond_to?(:add) && defined?(pbRgssExists?) &&
                        ([CITY] + rooms).all? { |id| pbRgssExists?(format("Data/Map%03d.rxdata", id)) }
    proposal = [rooms.dup.freeze, events.dup.freeze, landings.map { |row| row.dup.freeze }.freeze].freeze
    return @binding == proposal if @binding
    @binding = proposal
    EventHandlers.add(:on_map_or_spriteset_change, :blue_johto_hq_event_visuals,
                      proc { |_scene, _changed| sync })
    true
  end

  def self.flags
    return nil unless @binding && defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state
    flags = BlueJohtoPilot.progress
    flags if flags.is_a?(Hash)
  end

  def self.progress(create = false)
    all = flags
    return nil unless all
    return create ? (all[KEY] = {}) : {} unless all.key?(KEY)
    value = all[KEY]
    return nil unless value.is_a?(Hash) && (value.keys - BOOL - ["electrodes", "attempt"]).empty?
    return nil unless BOOL.all? { |key| !value.key?(key) || value[key] == true }
    return nil if !value["entered"] && !value.empty?
    done = value["electrodes"]
    return nil if value.key?("electrodes") && !(done.is_a?(Hash) &&
      done.all? { |id, result| ["1", "2", "3"].include?(id) && ["caught", "defeated"].include?(result) })
    return nil if value.key?("attempt") && !valid_token?(value["attempt"])
    return nil if value["security"] && !(value["west"] && value["east"])
    return nil if value["passwords"] && !value["security"]
    return nil if value["petrel"] && !value["passwords"]
    return nil if value["lance"] && !value["petrel"]
    return nil if value["ariana"] && !value["lance"]
    return nil if (value["bank"] || value["attempt"] || (done && !done.empty?)) && !value["ariana"]
    return nil if value["clear"] && !(value["bank"] && complete_electrodes?(value))
    value
  end

  def self.in_room?(room, index)
    @binding && @binding[0][index] == room && $game_map && $game_map.map_id == room && flags
  end

  def self.actor(name)
    id = @binding[1][name] if @binding
    return nil unless id && $game_map
    evt = $game_map.events[id]
    evt if evt && evt.respond_to?(:name) && evt.name == PREFIX + name.upcase
  end

  def self.mark_visibility(name, truth)
    e = actor(name)
    return false unless e && $game_self_switches
    key = [$game_map.map_id, @binding[1][name], "A"]
    return true if !!$game_self_switches[key] == truth
    $game_self_switches[key] = truth
    e.refresh if e.respond_to?(:refresh)
    true
  end

  def self.sync
    return false unless @binding && $game_map
    index = @binding[0].index($game_map.map_id)
    return false unless index && index > 0
    entry = progress
    return false unless entry
    if index == 1
      mark_visibility("alarm", !!entry["security"])
    elsif index == 2
      mark_visibility("gate", !!entry["passwords"])
    else
      clear_stale_ally
      recover_capture(entry) unless @battle
      (1..3).each do |i|
        mark_visibility("electrode#{i}", !!(entry["electrodes"] && entry["electrodes"][i.to_s]))
      end
    end
    true
  end

  def self.guide(room)
    return false unless in_room?(room, 0) && actor("guide")
    pbMessage(_INTL("A escada do fundo leva a uma área restrita. A saída da loja fica ao sul."))
    true
  end

  def self.down(room, index, dest, x, y)
    return false unless index.is_a?(Integer) && (0..2).cover?(index) && in_room?(room, index)
    return false unless @binding[0][index + 1] == dest && @binding[2][index + 1] == [x, y]
    entry = progress
    return false unless entry
    permitted = case index
                when 0 then BlueJohtoRedGyarados.lance_briefed?
                when 1 then entry["entered"] && entry["security"]
                when 2 then entry["entered"] && entry["passwords"] && entry["petrel"] && entry["lance"]
                end
    unless permitted
      pbMessage(_INTL("A passagem está bloqueada. Investigue a pista, o painel ou o andar atual."))
      return false
    end
    return false unless defined?(BlueRegionTravel) && BlueRegionTravel.respond_to?(:move_to)
    pbFadeOutIn { BlueRegionTravel.move_to([dest, x, y, 8]) }
    return false unless $game_map && $game_map.map_id == dest && $game_player &&
                        [$game_player.x, $game_player.y] == [x, y]
    if index == 0
      receipt = progress(true)
      return false unless receipt && BlueJohtoRedGyarados.lance_briefed?
      receipt["entered"] = true
    end
    true
  end

  def self.version
    defined?(BlueStory) && BlueStory.respond_to?(:stage) && BlueStory.stage == 3 ? 1 : 0
  end

  def self.natively_ready?
    return false if @battle || ($DEBUG && defined?(Input::CTRL) && Input.press?(Input::CTRL))
    $player && $player.respond_to?(:party) &&
      $player.party.any? { |mon| mon && mon.respond_to?(:able?) && mon.able? }
  end

  def self.exists?(kind, name, mode)
    defined?(GameData::Trainer) && GameData::Trainer.respond_to?(:exists?) && GameData::Trainer.exists?(kind, name, mode)
  end

  def self.run_trainer(role)
    kind, name = TRAINERS.fetch(role)
    return false unless natively_ready? && defined?(TrainerBattle) && TrainerBattle.respond_to?(:start) &&
                        exists?(kind, name, version)
    @battle = true
    begin
      TrainerBattle.start(kind, name, version) == true
    ensure
      @battle = false
    end
  end

  def self.trainer(room, role)
    required_room = role == :petrel ? 2 : 1
    return false unless [:west, :east, :petrel].include?(role) && in_room?(room, required_room) && actor(role.to_s)
    entry = progress
    return false unless entry && entry["entered"] && (role != :petrel || entry["passwords"])
    if entry[role.to_s]
      hint = { west: "Slowpoke Tail", east: "Raticate Tail", petrel: "Lance chegou ao corredor." }[role]
      pbMessage(_INTL("A pista continua válida: {1}", hint))
      return true
    end
    return false unless pbConfirmMessage(_INTL("Enfrentar o treinador Rocket?")) && run_trainer(role)
    receipt = progress
    return false unless receipt && receipt["entered"]
    receipt[role.to_s] = true
    hint = { west: "Slowpoke Tail", east: "Raticate Tail", petrel: "Lance chegou ao corredor." }[role]
    pbMessage(_INTL("Você ouviu a pista: {1}", hint))
    true
  end

  def self.alarm(room)
    return false unless in_room?(room, 1) && actor("alarm")
    entry = progress
    return false unless entry && entry["entered"] && !entry["security"] && !entry["alarm"]
    return false unless natively_ready?
    pbMessage(_INTL("O piso acionou o alarme! A patrulha Rocket apareceu."))
    return false unless run_trainer(:alarm)
    receipt = progress
    return false unless receipt
    receipt["alarm"] = true
    true
  end

  def self.security(room)
    return false unless in_room?(room, 1) && actor("security")
    entry = progress
    return false unless entry && entry["entered"]
    unless entry["west"] && entry["east"]
      pbMessage(_INTL("Painel: derrote os dois vigias antes de cortar o alarme."))
      return false
    end
    return false unless entry["security"] || pbConfirmMessage(_INTL("Desligar o alarme e destravar o próximo subsolo?"))
    entry["security"] = true
    sync
    pbMessage(_INTL("O alarme parou. A escada do B2 está liberada."))
    true
  end

  def self.gate(room)
    return false unless in_room?(room, 2) && actor("gate")
    pbMessage(_INTL("A porta exige as duas senhas dos vigias. Use o painel."))
    false
  end

  def self.passwords(room)
    return false unless in_room?(room, 2) && actor("passwords")
    entry = progress
    return false unless entry && entry["security"] && entry["west"] && entry["east"]
    unless entry["passwords"]
      options = ["Slowpoke Tail", "Raticate Tail", _INTL("Cancelar")]
      first = pbMessage(_INTL("Senha do oeste:"), options, 3)
      return false unless first.is_a?(Integer)
      second = first == 0 ? pbMessage(_INTL("Senha do leste:"), options, 3) : nil
      unless second == 1
        pbMessage(_INTL("Nenhuma mudança no painel. Confira as pistas dos vigias."))
        return false
      end
      return false unless in_room?(room, 2) && progress.equal?(entry)
      entry["passwords"] = true
    end
    return false unless mark_visibility("gate", true)
    pbMessage(_INTL("As senhas conferem. A porta abriu."))
    true
  end

  def self.lance(room)
    return false unless in_room?(room, 2) && actor("lance")
    entry = progress
    return false unless entry && entry["petrel"]
    entry["lance"] = true
    pbMessage(_INTL("Lance: Vou lutar ao seu lado no último subsolo. Depois cuidaremos dos dois bancos do gerador."))
    true
  end

  def self.own_ally?
    partner = $PokemonGlobal.partner if $PokemonGlobal && $PokemonGlobal.respond_to?(:partner)
    partner.is_a?(Array) && partner[0] == LANCE && partner[1] == "Lance"
  end

  def self.clear_stale_ally
    return false if @battle || !own_ally?
    $PokemonGlobal.partner = nil
    true
  end

  def self.ariana(room)
    return false unless in_room?(room, 3) && actor("ariana")
    entry = progress
    return false unless entry && entry["lance"] && entry["entered"]
    return true if entry["ariana"]
    clear_stale_ally
    mode = version
    return false unless natively_ready? && $PokemonGlobal && $PokemonGlobal.respond_to?(:partner) &&
                        $PokemonGlobal.respond_to?(:partner=) && $PokemonGlobal.partner.nil? &&
                        defined?(pbRegisterPartner) && defined?(TrainerBattle) && TrainerBattle.respond_to?(:start_core) &&
                        exists?(LANCE, "Lance", mode) && exists?(ARIANA, "Ariana", mode) &&
                        exists?(GRUNT, "Reforco", mode)
    return false unless pbConfirmMessage(_INTL("Lutar em dupla com Lance contra Ariana e seu reforço?"))
    return false unless natively_ready? && in_room?(room, 3) && $PokemonGlobal.partner.nil?
    save_owner = $PokemonGlobal
    @battle = true
    begin
      pbRegisterPartner(LANCE, "Lance", mode)
      return false unless own_ally?
      result = TrainerBattle.start_core([ARIANA, "Ariana", mode], [GRUNT, "Reforco", mode])
      return false unless BlueJohtoRedGyarados.native_outcome(result) == "defeated"
      receipt = progress
      return false unless receipt && receipt["lance"]
      receipt["ariana"] = true
    ensure
      save_owner.partner = nil if $PokemonGlobal.equal?(save_owner) && own_ally?
      @battle = false
    end
    pbMessage(_INTL("Ariana recuou. Agora podemos acessar os bancos do gerador."))
    true
  end

  def self.lance_bank(room)
    return false unless in_room?(room, 3) && actor("bank")
    entry = progress
    return false unless entry && entry["ariana"]
    unless entry["bank"]
      return false unless pbConfirmMessage(_INTL("Lance: Posso isolar os três fusíveis do meu lado agora?"))
      return false unless in_room?(room, 3) && progress.equal?(entry)
      entry["bank"] = true
    end
    pbMessage(_INTL("Lance: Meu lado do gerador está isolado. Falta resolver os três Electrode do seu lado."))
    true
  end

  def self.valid_token?(token)
    token.is_a?(Array) && token.length == 3 && token[0].is_a?(Integer) && (1..3).cover?(token[0]) &&
      token[1, 2].all? { |n| n.is_a?(Integer) && n >= 0 }
  end

  def self.owns_electrode(token)
    return :unknown unless valid_token?(token) && $player && $PokemonStorage && defined?(pbEachPokemon)
    found = false
    pbEachPokemon do |mon, _box|
      found = true if mon && mon.respond_to?(:species) && mon.species == :ELECTRODE &&
                      mon.instance_variable_get(TAG) == token
    end
    found ? :caught : :absent
  rescue StandardError
    :unknown
  end

  def self.recover_capture(entry)
    token = entry["attempt"]
    return false unless token && owns_electrode(token) == :caught
    (entry["electrodes"] ||= {})[token[0].to_s] = "caught"
    entry.delete("attempt")
    true
  end

  def self.electrode(room, number)
    return false unless number.is_a?(Integer) && (1..3).cover?(number) && in_room?(room, 3) &&
                        actor("electrode#{number}") && natively_ready?
    entry = progress
    return false unless entry && entry["ariana"]
    recover_capture(entry)
    if entry["electrodes"] && entry["electrodes"][number.to_s]
      sync
      return false
    end
    return false if entry["attempt"] && owns_electrode(entry["attempt"]) != :absent
    return false unless defined?(WildBattle) && WildBattle.respond_to?(:start_core) &&
                        defined?(GameData::Species) && GameData::Species.respond_to?(:exists?) &&
                        GameData::Species.exists?(:ELECTRODE) && $player.respond_to?(:public_ID)
    return false unless pbConfirmMessage(_INTL("Enfrentar o Electrode deste gerador?")) &&
                        natively_ready? && in_room?(room, 3) && progress.equal?(entry)
    opponent = Pokemon.new(:ELECTRODE, 23)
    return false unless opponent.respond_to?(:personalID)
    token = [number, $player.public_ID, opponent.personalID]
    return false unless valid_token?(token)
    opponent.instance_variable_set(TAG, token.dup.freeze)
    entry["attempt"] = token
    @battle = true
    begin
      outcome = BlueJohtoRedGyarados.native_outcome(WildBattle.start_core(opponent))
      return false unless progress.equal?(entry) && entry["attempt"] == token
      unless outcome
        recovery = owns_electrode(token)
        return false if recovery == :unknown
        entry.delete("attempt")
        return false unless recovery == :caught
        outcome = "caught"
      end
      (entry["electrodes"] ||= {})[number.to_s] = outcome
      entry.delete("attempt")
    ensure
      @battle = false
    end
    sync
    pbMessage(_INTL("Um dos três geradores do seu lado ficou desativado."))
    true
  end

  def self.complete_electrodes?(entry)
    done = entry["electrodes"]
    done.is_a?(Hash) && ["1", "2", "3"].all? { |number| ["caught", "defeated"].include?(done[number]) }
  end

  def self.generator(room)
    return false unless in_room?(room, 3) && actor("generator")
    entry, all = progress, flags
    return false unless all && entry && entry["entered"] && entry["ariana"] &&
                        entry["bank"] && complete_electrodes?(entry)
    if entry["clear"]
      pbMessage(_INTL("Gerador: sinal interrompido."))
      return true
    end
    return false unless pbConfirmMessage(_INTL("Desligar a transmissão Rocket agora?"))
    return false unless in_room?(room, 3) && progress.equal?(entry) && flags.equal?(all)
    # Deliberate last shared handoff: no old lake receipt, shop unlock, HM,
    # item, badge or radio state is copied or set by this module.
    entry["clear"] = true
    all["rocket_hq_cleared"] = true
    pbMessage(_INTL("A transmissão Rocket de Mahogany foi interrompida."))
    true
  end
end
