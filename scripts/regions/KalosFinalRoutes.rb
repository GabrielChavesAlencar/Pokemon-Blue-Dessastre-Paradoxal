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
    owned = HM_IDS.find { |id| waterfall_hm?(id) && $bag.has?(id) }
    chosen = owned || HM_IDS.find { |id| waterfall_hm?(id) }
    unless chosen
      pbMessage(_INTL("Este catálogo ainda não tem uma MO de Waterfall compatível."))
      return false
    end
    return false unless owned || pbReceiveItem(chosen)
    return false unless flags.equal?(local) && open? && $bag.has?(chosen)
    local[HM_KEY] = chosen.to_s
    pbMessage(_INTL("Com Iceberg, o registro local de Waterfall está liberado. Ensine o golpe de verdade a um Pokémon."))
    true
  end

  def self.learned_waterfall
    return nil unless $player
    $player.party.find { |mon| mon && !mon.egg? && !mon.fainted? && mon.hasMove?(:WATERFALL) }
  end

  def self.native_site?(beacon)
    return false unless $game_player && $PokemonGlobal && $PokemonGlobal.surfing &&
                        !$PokemonGlobal.ascending_waterfall && !$PokemonGlobal.descending_waterfall &&
                        beacon && beacon.id == 4901 && [beacon.x, beacon.y] == [22, 12] &&
                        [$game_player.x, $game_player.y, $game_player.direction] == [22, 13, 8]
    !!($game_player.pbFacingTerrainTag.waterfall)
  end

  def self.ascend_here(beacon)
    return false unless open? && native_site?(beacon)
    local = flags
    mon = learned_waterfall
    unless licensed_item(local) && mon
      pbMessage(_INTL("Registre a MO em Snowbelle e ensine Waterfall a um Pokémon apto da equipe."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Subir a cascata com {1}?", mon.name))
    return false unless flags.equal?(local) && open? && native_site?(beacon) && licensed_item(local) &&
                        learned_waterfall.equal?(mon)
    pbHiddenMoveAnimation(mon)
    return false unless flags.equal?(local) && open? && native_site?(beacon) && licensed_item(local) &&
                        learned_waterfall.equal?(mon)
    # Essentials owns the movement, direction, animation state, stats and
    # final stop. No warp, path through a wall, form replacement or fake proof.
    pbAscendWaterfall
    $PokemonGlobal.ascending_waterfall == true
  end
end
