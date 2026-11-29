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

  def self.board?(destination)
    return false unless flags && ready?
    case destination
    when :hill
      pbConfirmMessage(_INTL("Embarcar no monotrilho para o Bairro Alto?"))
    when :harbor
      pbConfirmMessage(_INTL("Embarcar no monotrilho para a Marina?"))
    else
      false
    end
  end

  def self.harbor_sign
    return unless flags
    pbMessage(_INTL("Marina de Coumarine. Fale com a atendente da estação para subir ao Bairro Alto."))
  end

  def self.diantha
    return unless flags
    pbMessage(_INTL("Diantha: Cada Pokémon reage de um jeito à batalha. A Mega Evolução mostra como o vínculo muda tudo."))
  end

  def self.hill_sign
    return unless flags
    pbMessage(_INTL("Bairro Alto. O Centro Pokémon fica a leste. A estação a oeste volta para a Marina."))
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

  def self.fly_hm
    local = flags
    return false unless local && ready? && defined?(BlueKalosTowerMega) &&
                        BlueKalosTowerMega.tutorial_complete? && defined?($bag) && $bag
    old = FLY_HMS.find { |id| id.to_s == local[FLY_KEY] && fly_item?(id) && $bag.has?(id) }
    if old
      pbMessage(_INTL("Sycamore: A Insígnia de Ramos é necessária para usar Fly fora da batalha."))
      return false
    end
    existing = FLY_HMS.find { |id| fly_item?(id) && $bag.has?(id) }
    hm = existing || FLY_HMS.find { |id| fly_item?(id) }
    return false unless hm
    pbMessage(_INTL("Sycamore: Leve a MO de Fly. A próxima insígnia permitirá o voo fora de batalha."))
    return false unless existing || pbReceiveItem(hm)
    return false unless $bag.has?(hm)
    local[FLY_KEY] = hm.to_s
    true
  end
end
