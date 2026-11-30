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

  def self.post_tower_complete?
    !defined?(BlueKalosTowerMega) || BlueKalosTowerMega.tutorial_complete?
  end

  def self.surf_item?(id)
    item = GameData::Item.try_get(id)
    item && item.respond_to?(:move) && item.move == :SURF
  end

  def self.route_open?
    local = flags
    return false unless local && ready? && rumble? && post_tower_complete? && defined?($bag) && $bag &&
                        defined?(BlueRegionalPolicy)
    hm = HM_IDS.find { |id| id.to_s == local[HM_KEY] && surf_item?(id) }
    !!(hm && $bag.has?(hm) && BlueRegionalPolicy.field_result(:SURF) == :allowed)
  end

  def self.route_blocked
    return unless flags
    if !rumble?
      pbMessage(_INTL("Para sair pelo leste, vença Korrina no ginásio de Shalour e receba a Insígnia Rumble."))
    elsif !post_tower_complete?
      pbMessage(_INTL("Com a Insígnia Rumble, volte à Torre Mestra e complete o treino de Mega Evolução no terraço."))
    else
      pbMessage(_INTL("Fale com seu rival junto à saída leste de Shalour para receber a MO de Surf."))
    end
  end

  def self.give_hm
    local = flags
    return false unless local && ready? && defined?($bag) && $bag
    return route_blocked unless rumble? && post_tower_complete?
    if route_open?
      pbMessage(_INTL("Seu rival: Ensine Surf a um Pokémon apto da equipe. Use o golpe na margem da enseada da Rota 12."))
      return false
    end
    existing = HM_IDS.find { |id| surf_item?(id) && $bag.has?(id) }
    hm = existing || HM_IDS.find { |id| surf_item?(id) }
    unless hm
      pbMessage(_INTL("Esta edição não tem a MO de Surf configurada."))
      return false
    end
    pbMessage(_INTL("Seu rival: Você venceu Korrina! Esta MO pode ajudar na travessia da Rota 12."))
    return false unless existing || pbReceiveItem(hm)
    return false unless $bag.has?(hm)
    local[HM_KEY] = hm.to_s
    true
  end

  def self.lapras
    local = flags
    return false unless local && route_open? && defined?($player) && $player
    return false if local["r12_lapras_received"] == true
    party = $player.party
    if party.length >= Settings::MAX_PARTY_SIZE
      pbMessage(_INTL("Criador: Abra espaço na equipe e volte para buscar Lapras."))
      return false
    end
    return false unless GameData::Species.try_get(:LAPRAS)
    return false unless pbConfirmMessage(_INTL("Criador: Você aceita cuidar do meu Lapras?"))
    gift = Pokemon.new(:LAPRAS, 30)
    pbAddToPartySilent(gift)
    return false unless party.any? { |member| member.equal?(gift) }
    local["r12_lapras_received"] = true
    pbMessage(_INTL("Lapras agora faz parte da sua equipe. Você pode ensiná-lo a usar Surf."))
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
