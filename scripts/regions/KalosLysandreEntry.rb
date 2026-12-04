# Café and first reception battle only; no teleport or lower-lab activation.
module BlueKalosLysandreEntry
  READY_FILE = "Data/blue-kalos-lysandre-entry-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_LYSANDRE_ENTRY_V1_READY".freeze
  SHELF_EVENT = [4103, "LYSANDRE_SHELF", 12, 4].freeze
  TRAINERS = {
    server: [:BLUE_KALOS_LYSANDRE_STAFF_M, "Balcao", "kalos_lysandre_server_won"],
    barista: [:BLUE_KALOS_LYSANDRE_STAFF_F, "Salao", "kalos_lysandre_barista_won"],
    lysandre: [:BLUE_KALOS_LYSANDRE_BOSS, "Lysandre", "kalos_lysandre_reception_won"]
  }.freeze
  STAFF = [:server, :barista].freeze

  def self.flags
    return nil unless defined?(BlueKalosAnistar)
    BlueKalosAnistar.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.cafe_open?
    !!(flags && ready? && BlueKalosAnistar.psychic_open?)
  end

  def self.staff_clear?(local)
    !!(local && STAFF.all? { |key| local[TRAINERS.fetch(key)[2]] == true })
  end

  def self.lab_open?
    local = flags
    !!(local && cafe_open? && staff_clear?(local) && local["kalos_lysandre_shelf_open"] == true)
  end

  # Future source can require the real battle outcome without this lot
  # providing a shortcut to the lower labs.
  def self.first_fight_won?
    local = flags
    !!(local && lab_open? && local[TRAINERS.fetch(:lysandre)[2]] == true)
  end

  def self.cafe_blocked
    return unless flags
    pbMessage(_INTL("A porta do café está fechada."))
  end

  def self.lab_blocked
    local = flags
    return unless local
    return cafe_blocked unless cafe_open?
    if staff_clear?(local)
      pbMessage(_INTL("A abertura está travada. Examine a estante ao lado."))
    else
      pbMessage(_INTL("Ainda não é seguro mexer na estante."))
    end
  end

  def self.anistar_report
    return unless defined?(BlueKalosAnistar)
    BlueKalosAnistar.guide
    return unless cafe_open?
    pbMessage(_INTL("Notícia da Flare: há movimentação no Café Lysandre. A fachada fica no lado sudeste da Avenida Sul de Lumiose."))
  end

  # Common route before any version-specific choice at the Flare HQ.
  def self.event_contact?(spec, map, actor)
    return false unless map && $game_map.equal?(map) && map.respond_to?(:events) &&
                        actor && $game_player.equal?(actor) && actor.respond_to?(:pbFacingEvent)
    events = map.events
    return false unless events.is_a?(Hash)
    id, name, x, y = spec
    event = events[id]
    !!(event && event.id == id && event.name == name && event.map_id == map.map_id &&
       [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event))
  end

  def self.shelf
    return false if @shelf_active
    local, map, actor = flags, $game_map, $game_player
    return false unless local && cafe_open? && event_contact?(SHELF_EVENT, map, actor)
    return lab_blocked unless staff_clear?(local)
    if local["kalos_lysandre_shelf_open"] == true
      pbMessage(_INTL("A abertura atrás da estante está livre."))
      return false
    end
    @shelf_active = true
    begin
      return false unless pbConfirmMessage(_INTL("A estante esconde um trinco. Abrir?"))
      return false unless flags.equal?(local) && cafe_open? && staff_clear?(local) &&
                          local["kalos_lysandre_shelf_open"] != true &&
                          event_contact?(SHELF_EVENT, map, actor)
      local["kalos_lysandre_shelf_open"] = true
      pbMessage(_INTL("A passagem secreta para a recepção se abriu."))
      true
    ensure
      @shelf_active = false
    end
  end

  def self.reception
    return unless lab_open?
    if first_fight_won?
      pbMessage(_INTL("A recepção está livre. A saída sobe pela escada para o café."))
    else
      pbMessage(_INTL("Há uma pessoa no corredor interno. Para sair, suba a escada atrás de você."))
    end
  end

  def self.lower_post
    return unless lab_open?
    pbMessage(_INTL("A passagem inferior ainda está isolada. A escada para o café fica ao sul."))
  end

  def self.battle(key)
    local = flags
    info = TRAINERS[key]
    return false unless local && info && cafe_open?
    return false if key == :lysandre && !lab_open?
    kind, name, receipt = info
    return false if local[receipt] == true
    return false unless BlueKalosLaverreGym.native_win?(kind, name) && flags.equal?(local) &&
                        cafe_open? && (key != :lysandre || lab_open?)
    local[receipt] = true
    if key == :lysandre
      pbMessage(_INTL("Lysandre recuou. A passagem para os níveis inferiores continua selada."))
    elsif staff_clear?(local)
      pbMessage(_INTL("O salão está livre. Há uma trava escondida na estante."))
    end
    true
  end
end
