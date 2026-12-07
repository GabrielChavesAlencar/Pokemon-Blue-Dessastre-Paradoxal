# Monorail transfers are native map event commands with local confirmation.
module BlueKalosCoumarineRail
  READY_FILE = "Data/blue-kalos-coumarine-rail-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_COUMARINE_RAIL_V1_READY".freeze
  FLY_HMS = [:HM02, :HMFLY].freeze
  FLY_KEY = "coumarine_fly_hm".freeze

  def self.flags
    return nil unless defined?(BlueKalosCoumarineCoast)
    BlueKalosCoumarineCoast.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  # Existing platform events are both #2, but differ in physical position,
  # target and arrival tile. The actual destination ID stays in the staged
  # native Transfer Player command; this module never supplies an ID.
  PLATFORMS = {
    hill: ["Kalos Portal COUMARINE_ESTACAO_ALTA", [9, 4].freeze, [8, 5].freeze].freeze,
    harbor: ["Kalos Portal COUMARINE_ESTACAO_MARINA", [8, 4].freeze, [9, 5].freeze].freeze
  }.freeze

  # Exact MapID Lab station pair from the pinned Kalos registry, not a
  # general permit for high IDs. Legacy fixtures use their own low aliases.
  MAPID_LAB_STATIONS = {hill: [5041, 5040].freeze, harbor: [5040, 5041].freeze}.freeze

  def self.station_ids?(destination, from, to)
    return false unless from.is_a?(Integer) && to.is_a?(Integer) && from != to
    return true if from.between?(1, 999) && to.between?(1, 999)
    MAPID_LAB_STATIONS[destination] == [from, to]
  end

  def self.uphill_allowed?(local, origin)
    return false unless local && flags.equal?(local) && ready?
    return true if origin.between?(1, 999)
    origin == MAPID_LAB_STATIONS[:hill][0] && defined?(BlueKalosRoute12Surf) &&
      BlueKalosRoute12Surf.route_open?(true) == true
  end

  def self.safe_marina_return?(path, origin, target)
    return false unless defined?(RPG::Map) && respond_to?(:load_data, true)
    raw = load_data(path)
    return false unless raw.is_a?(RPG::Map) && [raw.width, raw.height] == [19, 15] &&
                        raw.events.is_a?(Hash)
    portal = raw.events[2]
    name, platform, arrival = PLATFORMS.fetch(:hill)
    return false unless portal && portal.id == 2 && portal.name == name &&
                        [portal.x, portal.y] == platform && portal.pages.is_a?(Array) &&
                        portal.pages.length == 1
    commands = portal.pages.first.list
    return false unless commands.is_a?(Array) && commands.length == 5 &&
                        commands.map { |cmd| [cmd.code, cmd.indent] } ==
                          [[111, 0], [201, 1], [0, 1], [412, 0], [0, 0]]
    gate, transfer, *ends = commands
    gate.parameters == [12, "BlueKalosCoumarineRail.board?(:hill)"] &&
      ends.all? { |cmd| cmd.parameters == [] } &&
      station_ids?(:hill, target, origin) &&
      transfer.parameters == [0, origin, *arrival, 2, 0]
  rescue StandardError
    # A missing, corrupt or wrong map is not a safe destination.
    false
  end

  private_class_method :safe_marina_return?

  def self.station_transfer(destination, map)
    expected = PLATFORMS[destination]
    return nil unless expected && map && map.respond_to?(:events) && map.events.is_a?(Hash)
    portal = map.events[2]
    name, platform, arrival = expected
    return nil unless portal && portal.respond_to?(:list) && portal.id == 2 &&
                      portal.map_id == map.map_id && portal.name == name &&
                      [portal.x, portal.y] == platform && portal.list.is_a?(Array)
    gate, transfer, branch_end, condition_end, page_end = portal.list
    return nil unless portal.list.length == 5 &&
                      portal.list.all? { |cmd| cmd.respond_to?(:code) && cmd.respond_to?(:indent) && cmd.respond_to?(:parameters) } &&
                      portal.list.map { |cmd| [cmd.code, cmd.indent] } ==
                        [[111, 0], [201, 1], [0, 1], [412, 0], [0, 0]] &&
                      gate.parameters == [12, "BlueKalosCoumarineRail.board?(:#{destination})"] &&
                      [branch_end, condition_end, page_end].all? { |cmd| cmd.parameters == [] }
    args = transfer.parameters
    return nil unless args.is_a?(Array) && args.length == 6 &&
                      args.all? { |n| n.is_a?(Integer) } && args[0] == 0 &&
                      station_ids?(destination, map.map_id, args[1]) &&
                      args[2, 2] == arrival && args[4, 2] == [2, 0]
    path = sprintf("Data/Map%03d.rxdata", args[1])
    return nil unless (defined?(pbRgssExists?) ? pbRgssExists?(path) : File.file?(path))
    return nil if destination == :harbor && !safe_marina_return?(path, map.map_id, args[1])
    [portal, args.dup]
  end

  def self.board?(destination)
    return false if @boarding
    return false unless PLATFORMS.key?(destination) && defined?(BlueKalosOpening)
    state = BlueKalosOpening.regional_state
    map, actor, temp = $game_map, $game_player, $game_temp
    return false unless state && map && actor && actor.respond_to?(:x) && actor.respond_to?(:y) &&
                        temp && !temp.player_transferring
    position = [actor.x, actor.y]
    # The descent is an escape route. It needs a valid physical station and
    # native transfer, not the readiness marker or the outbound story record.
    local = flags if destination == :hill
    departure = station_transfer(destination, map)
    return false unless departure && actor.pbFacingEvent(true).equal?(departure[0])
    return false if destination == :hill && !uphill_allowed?(local, map.map_id)
    unless actor.can_map_transfer_with_follower?
      pbMessage(_INTL("Atendente: Seu acompanhante não pode embarcar. Dispense-o antes de voltar à plataforma."))
      return false
    end
    prompt = destination == :hill ? _INTL("Embarcar no monotrilho para o Bairro Alto?") :
                                    _INTL("Embarcar no monotrilho para a Marina?")
    @boarding = true
    begin
      return false unless pbConfirmMessage(prompt)
      return false unless BlueKalosOpening.regional_state.equal?(state) &&
                          $game_map.equal?(map) && $game_player.equal?(actor) &&
                          $game_temp.equal?(temp) && !temp.player_transferring &&
                          [actor.x, actor.y] == position &&
                          actor.can_map_transfer_with_follower?
      return false if destination == :hill && !uphill_allowed?(local, map.map_id)
      current = station_transfer(destination, map)
      !!(current && current[0].equal?(departure[0]) && current[1] == departure[1] &&
         actor.pbFacingEvent(true).equal?(current[0]))
    ensure
      @boarding = false
    end
  end

  def self.harbor_sign
    return unless flags
    pbMessage(_INTL("Marina de Coumarine. Para subir ao Bairro Alto, fale com a atendente na estação. Para voltar à Rota 12, saia pelo oeste."))
  end

  def self.diantha
    return unless flags
    pbMessage(_INTL("Diantha: Cada Pokémon reage de um jeito à batalha. A Mega Evolução mostra como o vínculo muda tudo."))
  end

  def self.hill_sign
    return unless flags
    pbMessage(_INTL("Bairro Alto. O Centro Pokémon fica a leste. Para voltar à Marina, entre na estação a oeste e fale com a atendente."))
  end

  def self.heal
    return false unless flags && defined?($player) && $player && !$player.party.empty?
    return false unless pbConfirmMessage(_INTL("Enfermeira: Quer descansar seus Pokémon?"))
    $player.heal_party
    pbMessage(_INTL("Sua equipe está recuperada."))
    true
  end

  def self.good_rod
    local = flags
    return false unless local && ready? && defined?($bag) && $bag
    return false if local["coumarine_goodrod_received"] == true
    return false unless GameData::Item.try_get(:GOODROD)
    return false unless $bag.has?(:GOODROD) || pbReceiveItem(:GOODROD)
    local["coumarine_goodrod_received"] = true
    pbMessage(_INTL("Pescador: A Super Vara fica para outra viagem. Use esta Vara Boa perto da água!"))
    true
  end

  def self.fly_item?(id)
    item = GameData::Item.try_get(id)
    item && item.respond_to?(:move) && item.move == :FLY
  end

  # One exact reward event, not the same #2001 in the Marina or its Center.
  SYCAMORE = [5041, 2001, "KALOS_COUMARINE_SYCAMORE", 5, 7].freeze

  def self.sycamore_context
    local, map, actor, bag = flags, $game_map, $game_player, $bag
    return nil unless local && ready? && defined?(BlueKalosTowerMega) &&
                      BlueKalosTowerMega.tutorial_complete? && bag && bag.respond_to?(:has?) &&
                      map && map.respond_to?(:map_id) && map.respond_to?(:events) &&
                      actor && actor.respond_to?(:pbFacingEvent)
    high_id, number, name, x, y = SYCAMORE
    id = map.map_id
    return nil unless id.is_a?(Integer) && (id.between?(1, 999) || id == high_id)
    events = map.events
    return nil unless events.is_a?(Hash)
    event = events[number]
    return nil unless event && event.id == number && event.map_id == id && event.name == name &&
                      [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event)
    [local, map, actor, bag, event]
  end

  def self.same_sycamore_context?(original)
    live = sycamore_context
    live && live.zip(original).all? { |now, first| now.equal?(first) }
  end

  def self.fly_hm
    return false if @granting_fly
    context = sycamore_context
    return false unless context
    local, _, _, bag = context
    @granting_fly = true
    begin
      old = FLY_HMS.find { |id| id.to_s == local[FLY_KEY] && fly_item?(id) && bag.has?(id) }
      if old
        pbMessage(_INTL("Sycamore: A Insígnia de Ramos é necessária para usar Fly fora da batalha."))
        return false
      end
      return false unless FLY_HMS.any? { |id| fly_item?(id) }
      pbMessage(_INTL("Sycamore: Esta é a MO de Fly. Para voar fora de batalha, ensine o golpe a um Pokémon e conquiste a Insígnia Planta de Ramos."))
      return false unless same_sycamore_context?(context)
      candidates = FLY_HMS.select { |id| fly_item?(id) }
      existing = candidates.find { |id| bag.has?(id) }
      hm = existing || candidates.first
      return false unless hm && (existing || pbReceiveItem(hm))
      return false unless same_sycamore_context?(context) && fly_item?(hm) && bag.has?(hm)
      local[FLY_KEY] = hm.to_s
      true
    ensure
      @granting_fly = false
    end
  end
end
