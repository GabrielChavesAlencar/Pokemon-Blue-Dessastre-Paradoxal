# Teaching and regional acquisition only. Essentials' native Surf handler
# owns Pokémon selection, animation, encounters and leaving the water.
module BlueKalosRoute12Surf
  REGION = "KALOS".freeze
  READY_FILE = "Data/blue-kalos-r12-surf-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_R12_SURF_V1_READY".freeze
  HM_IDS = [:HM03, :HMSURF].freeze
  HM_KEY = "shalour_surf_hm".freeze

  def self.flags
    return nil unless defined?(BlueKalosReflection)
    BlueKalosReflection.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.rumble?
    state = BlueKalosOpening.regional_state
    local = flags
    !!(state && local && local["shalour_korrina_won"] == true && defined?(BlueRegions) &&
       BlueRegions.known?(REGION) && BlueRegions.local_achievements(state, REGION).include?("RUMBLE"))
  end

  def self.post_tower_complete?(mega_required = true)
    return false unless mega_required == true || mega_required == false
    # Only a bundle assembled as the standalone preview can omit the
    # Terrace. A full composition with a missing script must stay shut.
    return mega_required == false unless defined?(BlueKalosTowerMega)
    BlueKalosTowerMega.respond_to?(:ready?) && BlueKalosTowerMega.respond_to?(:tutorial_complete?) &&
      BlueKalosTowerMega.ready? && BlueKalosTowerMega.tutorial_complete?
  end

  def self.surf_item?(id)
    return false unless defined?(GameData::Item) && defined?(GameData::Move) &&
                        GameData::Move.try_get(:SURF)
    item = GameData::Item.try_get(id)
    !!(item && item.id == id && item.respond_to?(:is_HM?) && item.is_HM? && item.move == :SURF)
  end

  def self.route_open?(mega_required = true)
    local = flags
    return false unless local && ready? && rumble? && post_tower_complete?(mega_required) &&
                        $bag && defined?(BlueRegionalPolicy)
    hm = HM_IDS.find { |id| id.to_s == local[HM_KEY] && surf_item?(id) }
    !!(hm && $bag.has?(hm) && BlueRegionalPolicy.field_result(:SURF) == :allowed)
  end

  def self.route_blocked(mega_required = true)
    return unless flags
    if !rumble?
      pbMessage(_INTL("Para sair pelo leste, vença Korrina no ginásio de Shalour e receba a Insígnia Rumble."))
    elsif !post_tower_complete?(mega_required)
      pbMessage(_INTL("Com a Insígnia Rumble, volte à Torre Mestra e complete o treino de Mega Evolução no terraço."))
    else
      pbMessage(_INTL("Fale com seu rival junto à saída leste de Shalour para receber a MO de Surf."))
    end
  end

  def self.surf_contact?(local, map, actor, player, name, tile)
    return false unless local && flags.equal?(local) && ready? && player && $player.equal?(player) &&
                        map && $game_map.equal?(map) && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent)
    events = map.events
    return false unless events.is_a?(Hash)
    event = events[1701]
    !!(event && event.id == 1701 && event.name == name && event.map_id == map.map_id &&
       [event.x, event.y] == tile && actor.pbFacingEvent(true).equal?(event))
  end

  def self.handoff_allowed?(local, map, actor, player, bag, mega_required)
    surf_contact?(local, map, actor, player, "KALOS_R12_RIVAL_SURF", [32, 12]) &&
      rumble? && post_tower_complete?(mega_required) && bag && $bag.equal?(bag)
  end

  def self.give_hm(mega_required = true)
    return false if @surf_handoff
    local, map, actor, player, bag = flags, $game_map, $game_player, $player, $bag
    return false unless surf_contact?(local, map, actor, player, "KALOS_R12_RIVAL_SURF", [32, 12])
    return route_blocked(mega_required) unless rumble? && post_tower_complete?(mega_required) && bag
    if route_open?(mega_required)
      pbMessage(_INTL("Seu rival: Ensine Surf a um Pokémon apto da equipe. Use o golpe na margem da enseada da Rota 12."))
      return false
    end
    existing = HM_IDS.find { |id| surf_item?(id) && bag.has?(id) }
    if local.key?(HM_KEY) && !existing
      pbMessage(_INTL("Seu rival: O registro de Surf já existe. Confira a MO que você recebeu."))
      return false
    end
    hm = existing || HM_IDS.find { |id| surf_item?(id) }
    unless hm
      pbMessage(_INTL("Esta edição não tem a MO de Surf configurada."))
      return false
    end
    @surf_handoff = true
    begin
      pbMessage(_INTL("Seu rival: Você venceu Korrina! Esta MO pode ajudar na travessia da Rota 12."))
      return false unless handoff_allowed?(local, map, actor, player, bag, mega_required) && surf_item?(hm)
      unless bag.has?(hm)
        return false if local.key?(HM_KEY) || HM_IDS.any? { |id| surf_item?(id) && bag.has?(id) }
        return false unless pbReceiveItem(hm)
      end
      return false unless handoff_allowed?(local, map, actor, player, bag, mega_required) &&
                          surf_item?(hm) && bag.has?(hm)
      local[HM_KEY] = hm.to_s
    ensure
      @surf_handoff = false
    end
    true
  end

  def self.lapras(mega_required = true)
    return false if @lapras_handoff
    local, map, actor, player = flags, $game_map, $game_player, $player
    return false unless surf_contact?(local, map, actor, player, "KALOS_R12_BREEDER", [4, 12]) &&
                        route_open?(mega_required) && !local.key?("r12_lapras_received")
    if player.party_full?
      pbMessage(_INTL("Criador: Abra espaço na equipe e volte para buscar Lapras."))
      return false
    end
    return false unless GameData::Species.try_get(:LAPRAS)
    party = player.party
    @lapras_handoff = true
    begin
      return false unless pbConfirmMessage(_INTL("Criador: Você aceita cuidar do meu Lapras?"))
      return false unless surf_contact?(local, map, actor, player, "KALOS_R12_BREEDER", [4, 12]) &&
                          route_open?(mega_required) && !local.key?("r12_lapras_received") &&
                          player.party.equal?(party) && !player.party_full?
      gift = Pokemon.new(:LAPRAS, 30)
      return false unless gift.respond_to?(:compatible_with_move?) && gift.compatible_with_move?(:SURF)
      pbAddToPartySilent(gift)
      return false unless $player.equal?(player) && flags.equal?(local) &&
                          player.party.equal?(party) && party.any? { |member| member.equal?(gift) }
      local["r12_lapras_received"] = true
      pbMessage(_INTL("Lapras agora faz parte da sua equipe. Você pode ensiná-lo a usar Surf."))
    ensure
      @lapras_handoff = false
    end
    true
  end

  def self.west_sign
    return unless flags
    pbMessage(_INTL("Enseada da Rota 12. Ensine Surf a um Pokémon apto da equipe e use o golpe de frente para a água."))
  end

  def self.east_sign
    return unless flags
    pbMessage(_INTL("Margem leste da enseada. Para voltar a Shalour, use Surf rumo à margem oeste."))
  end
end
