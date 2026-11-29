# Never joins the wings or opens the main route past the eastern frontier.
module BlueKalosLostHotel
  READY_FILE = "Data/blue-kalos-lost-hotel-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_LOST_HOTEL_V1_READY".freeze
  BOULDER = 3601
  ORIGIN = [25, 10].freeze
  TARGET = [25, 9].freeze
  STAND = [25, 11].freeze
  TRAINERS = {
    rui: [:BLUE_KALOS_HOTEL_PUNK_M, "Rui", :north],
    lia: [:BLUE_KALOS_HOTEL_PUNK_F, "Lia", :north],
    teo: [:BLUE_KALOS_HOTEL_PUNK_M, "Teo", :south]
  }.freeze

  def self.flags
    return nil unless defined?(BlueKalosAutumnRoutes)
    BlueKalosAutumnRoutes.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.hotel_open?
    !!(flags && ready? && BlueKalosAutumnRoutes.open?)
  end

  def self.south_open?
    local = flags
    !!(local && hotel_open? && local["kalos_hotel_r16_boulder_moved"] == true)
  end

  def self.hotel_blocked
    return unless flags
    pbMessage(_INTL("O acesso ao hotel está interditado. Confirme que a fábrica retomou a produção."))
  end

  def self.south_blocked
    return hotel_blocked unless hotel_open?
    pbMessage(_INTL("Desobstrua a escada: use Strength na pedra ao lado do corredor."))
  end

  def self.north_post
    return unless flags
    pbMessage(_INTL("Hotel Perdido, ala norte. A volta é por esta mesma escada da Rota 15."))
  end

  def self.south_post
    return unless flags
    pbMessage(_INTL("Hotel Perdido, ala sul. Desloque a pedra para liberar a escada da Rota 16."))
  end

  def self.north_wall
    return unless flags
    pbMessage(_INTL("As salas mais profundas estão isoladas pelo desabamento."))
  end

  def self.can_push?(event)
    local = flags
    return false unless local && hotel_open? && event && event.id == BOULDER &&
                        [event.x, event.y] == ORIGIN &&
                        $game_player && [$game_player.x, $game_player.y] == STAND &&
                        $game_player.direction == 8 && $PokemonMap &&
                        defined?(BlueKalosCyllageField) && defined?(BlueRegions)
    return false if local["kalos_hotel_r16_boulder_moved"] == true
    item = BlueKalosCyllageField::HM_CANDIDATES.find do |id|
      id.to_s == local["cyllage_strength_hm"] && BlueKalosCyllageField.strength_item?(id)
    end
    state = BlueKalosOpening.regional_state
    unless item && $bag && $bag.has?(item) && BlueKalosCyllageField.route_open? && state &&
           BlueRegions.field_access(state, "KALOS", "STRENGTH", true) == :allowed &&
           $player && $player.party.any? { |mon| !mon.egg? && !mon.fainted? && mon.hasMove?(:STRENGTH) }
      pbMessage(_INTL("Traga o HM de Strength de Cyllage, a Insígnia Penhasco e um Pokémon apto que saiba o golpe."))
      return false
    end
    true
  end

  def self.confirm_push(event)
    local = flags
    return false unless local && hotel_open? && event && event.id == BOULDER && [event.x, event.y] == TARGET
    local["kalos_hotel_r16_boulder_moved"] = true
    true
  end

  def self.battle(key)
    local = flags
    info = TRAINERS[key]
    return false unless local && info && hotel_open?
    kind, name, wing = info
    return false if wing == :south && !south_open?
    receipt = "kalos_hotel_" + key.to_s + "_won"
    return false if local[receipt] == true
    return false unless BlueKalosLaverreGym.native_win?(kind, name) && flags.equal?(local) &&
                        hotel_open? && (wing != :south || south_open?)
    local[receipt] = true
    true
  end

  def self.fling
    local = flags
    return false unless local && south_open? && local["kalos_hotel_tm56_received"] != true
    item = GameData::Item.try_get(:TM56)
    return false unless item && item.respond_to?(:move) && item.move == :FLING
    unless pbReceiveItem(:TM56)
      pbMessage(_INTL("Abra espaço na mochila e volte para buscar a MT."))
      return false
    end
    local["kalos_hotel_tm56_received"] = true
    true
  end
end
