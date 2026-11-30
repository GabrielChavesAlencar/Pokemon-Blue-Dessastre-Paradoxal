# Isolated Sea Spirit's Den observation only. No encounter callback,
# wild-battle call, variables, native roamer override or proof mutation.
module BlueKalosSeaSpiritsDen
  READY_FILE = "Data/blue-kalos-sea-spirits-den-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_SEA_SPIRITS_DEN_PREVIEW_V1_READY".freeze

  # X and Y share the mapping; it is based on the authentic Kalos starter,
  # not edition, current party, a Pokédex flag or a traded evolved form.
  BIRD_BY_STARTER = {"CHESPIN" => :ARTICUNO, "FENNEKIN" => :ZAPDOS,
                     "FROAKIE" => :MOLTRES}.freeze

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.predicted_bird
    return nil unless defined?(BlueKalosOpening) && defined?(BlueKalosLeagueHall)
    state = BlueKalosOpening.regional_state
    return nil unless state && state["initial"] == "KALOS"
    local = state["kalos_opening"]  # Read only; do not initialize save fields.
    return nil unless local.is_a?(Hash) && BlueKalosLeagueHall.ready? && BlueKalosLeagueHall.archive(local)
    BIRD_BY_STARTER[local["starter"]]
  end

  def self.trained_surf?
    return false unless defined?(BlueKalosRoute12Surf) && BlueKalosRoute12Surf.route_open? && $player
    $player.party.any? { |mon| mon && !mon.egg? && !mon.fainted? && mon.hasMove?(:SURF) }
  end

  def self.door_open?
    !!(ready? && predicted_bird && trained_surf?)
  end

  def self.door_blocked
    pbMessage(_INTL("O acesso ao vestíbulo exige o Hall regional, um inicial de Kalos registrado e Surf disponível. O retorno pela baía permanece livre."))
  end

  def self.bay_sign
    pbMessage(_INTL("A gruta fica ao norte. Há uma travessia de retorno à margem sul. Os avistamentos ainda não foram comprovados."))
  end

  def self.ferry_offer?
    pbConfirmMessage(_INTL("Pegar a travessia de volta para a margem sul?"))
  end

  def self.observe
    bird = predicted_bird
    data = GameData::Species.try_get(bird) if bird && defined?(GameData::Species)
    if data
      pbMessage(_INTL("O registro do inicial indica {1}, mas não há avistamentos comprovados. Não há um encontro nesta gruta.", data.name))
    else
      pbMessage(_INTL("Nenhuma ave tem avistamentos comprovados. A saída fica ao sul."))
    end
    false
  end
end
