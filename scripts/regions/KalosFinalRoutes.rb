# Local Waterfall permission at the authored R22 action, not a global hook.
module BlueKalosFinalRoutes
  READY_FILE = "Data/blue-kalos-final-routes-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_FINAL_ROUTES_V1_READY".freeze
  HM_KEY = "kalos_final_waterfall_hm".freeze
  HM_IDS = [:HMWATERFALL, :HM05, :HM07].freeze

  def self.flags
    BlueKalosSnowbelleGym.flags if defined?(BlueKalosSnowbelleGym)
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.open?
    !!(flags && ready? && BlueKalosSnowbelleGym.iceberg_open?)
  end

  def self.blocked
    return unless flags
    pbMessage(_INTL("A trilha só abre depois de vencer Wulfric e conquistar a Insígnia Iceberg em Kalos."))
  end

  def self.west_post
    return blocked unless open?
    pbMessage(_INTL("A Rota 21 segue a oeste. As saídas da Liga e de Santalune ainda estão fechadas."))
  end

  def self.r21_post
    return unless flags
    pbMessage(_INTL("Snowbelle a leste; siga a trilha para o pórtico ao norte."))
  end

  def self.portico_post
    return unless flags
    pbMessage(_INTL("O pórtico liga as trilhas 21 e 22. O caminho seco não exige Waterfall."))
  end

  def self.sealed_league
    return unless flags
    pbMessage(_INTL("O caminho ao norte está fechado. A Rota 21 fica ao sul; a Rota 22, a leste."))
  end

  def self.waterfall_post(active)
    return unless flags
    if active
      pbMessage(_INTL("Na água, fique de frente para a cascata, olhando para o norte. Use Waterfall com um Pokémon que conheça o golpe. Há uma saída seca no alto."))
    else
      pbMessage(_INTL("A cascata lateral está interditada. A trilha seca de volta ao pórtico fica a oeste."))
    end
  end

  def self.waterfall_hm?(id)
    item = GameData::Item.try_get(id)
    !!(item && item.respond_to?(:is_HM?) && item.is_HM? && item.respond_to?(:move) && item.move == :WATERFALL)
  end

  def self.licensed_item(local)
    return nil unless local && $bag
    HM_IDS.find { |id| id.to_s == local[HM_KEY] && waterfall_hm?(id) && $bag.has?(id) }
  end

  def self.give_waterfall
    local = flags
    return false unless local && open? && $bag
    if licensed_item(local)
      pbMessage(_INTL("A MO de Waterfall já está registrada. Ensine o golpe a um Pokémon da equipe antes de entrar na água."))
      return false
    end
    # Shauna makes the native gift on R19. Preserve compatibility with an
    # actual Waterfall HM already held by a save from the earlier bundle.
    owned = HM_IDS.find { |id| waterfall_hm?(id) && $bag.has?(id) }
    unless owned
      pbMessage(_INTL("Na ponte da Rota 19, desafie Shauna, Tierno e Trevor para receber a MO."))
      return false
    end
    return false unless flags.equal?(local) && open? && $bag.has?(owned)
    local[HM_KEY] = owned.to_s
    pbMessage(_INTL("Com Iceberg, o registro local de Waterfall está liberado. Ensine o golpe de verdade a um Pokémon."))
    true
  end

  def self.learned_waterfall(selected = nil)
    return nil unless $player
    candidates = $player.party.select { |mon| mon && !mon.egg? && !mon.fainted? && mon.hasMove?(:WATERFALL) }
    return candidates.find { |mon| mon.equal?(selected) } if selected
    candidates.first
  end

  def self.waterfall_beacon
    return nil unless defined?(BlueKalosOpening) && BlueKalosOpening.regional_state &&
                      $game_map && $game_map.respond_to?(:events)
    events = $game_map.events
    return nil unless events.is_a?(Hash)
    beacon = events[4901]
    return nil unless beacon && beacon.respond_to?(:name) && beacon.respond_to?(:map_id) &&
                      beacon.name == "R22_NATIVE_WATERFALL_BEACON" &&
                      beacon.map_id == $game_map.map_id && beacon.id == 4901 &&
                      [beacon.x, beacon.y] == [22, 12]
    beacon
  end

  def self.waterfall_context?
    !!waterfall_beacon
  end

  def self.native_site?(beacon)
    return false unless beacon && waterfall_beacon.equal?(beacon) && $game_player &&
                        $PokemonGlobal && $PokemonGlobal.surfing &&
                        !$PokemonGlobal.ascending_waterfall && !$PokemonGlobal.descending_waterfall &&
                        [$game_player.x, $game_player.y, $game_player.direction] == [22, 13, 8]
    terrain = $game_player.pbFacingTerrainTag
    !!(terrain && terrain.waterfall)
  end

  def self.waterfall_allowed?(selected = nil, show_message = false)
    return false unless waterfall_context?
    local = flags
    allowed = local && open? && native_site?(waterfall_beacon) &&
              licensed_item(local) && learned_waterfall(selected)
    if !allowed && show_message
      pbMessage(_INTL("Na base da cascata, tenha a Insígnia Iceberg, a MO de Waterfall registrada e um Pokémon apto que conheça o golpe."))
    end
    !!allowed
  end

  # The shared native effect wrapper accepts only the one checked call below.
  # Downward traversal and other regions never use this authorization.
  def self.native_ascent_authorized?
    return false unless @authorized_ascent
    local, beacon, mon = @authorized_ascent
    flags.equal?(local) && native_site?(beacon) && waterfall_allowed?(mon)
  end

  def self.ascend_here(beacon, selected = nil)
    return false if @ascent_in_progress || !native_site?(beacon) || !waterfall_allowed?(selected, true)
    local = flags
    mon = learned_waterfall(selected)
    @ascent_in_progress = true
    begin
      return false unless pbConfirmMessage(_INTL("Subir a cascata com {1}?", mon.name))
      return false unless flags.equal?(local) && native_site?(beacon) && waterfall_allowed?(mon)
      pbHiddenMoveAnimation(mon)
      return false unless flags.equal?(local) && native_site?(beacon) && waterfall_allowed?(mon)
      @authorized_ascent = [local, beacon, mon]
      pbAscendWaterfall
      $PokemonGlobal.ascending_waterfall == true
    ensure
      @authorized_ascent = nil
      @ascent_in_progress = false
    end
  end
end
