# Regional lab credentials, separate from any other area's keys.
module BlueKalosLysandreWings
  READY_FILE = "Data/blue-kalos-lysandre-wings-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_LYSANDRE_WINGS_V1_READY".freeze
  TRAINERS = {aliana: "Aliana", celosia: "Celosia", bryony: "Bryony", mable: "Mable"}.freeze
  WINGS = {west: ["lysandre_west_key", [:aliana]], east: ["lysandre_east_key", [:celosia, :bryony]]}.freeze
  LIFT_KEY = "lysandre_elevator_key".freeze

  def self.flags
    return nil unless defined?(BlueKalosLysandreEntry)
    BlueKalosLysandreEntry.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.floor_open?
    !!(flags && ready? && BlueKalosLysandreEntry.first_fight_won?)
  end

  def self.won?(local, key)
    local["lysandre_wing_" + key.to_s + "_won"] == true
  end

  def self.wing_keys?(local)
    WINGS.values.all? { |receipt, guards| local[receipt] == true && guards.all? { |key| won?(local, key) } }
  end

  def self.elevator_open?
    local = flags
    !!(local && floor_open? && wing_keys?(local) && won?(local, :mable) && local[LIFT_KEY] == true)
  end

  def self.board_elevator?
    local = flags
    unless elevator_open?
      lift_status
      return false
    end
    return false unless pbConfirmMessage(_INTL("Embarcar para o segundo subsolo (B2)?"))
    # The conditional command invokes this at the physical elevator; use
    # the live save again before permitting its native transfer command.
    !!(flags.equal?(local) && elevator_open?)
  end

  def self.floor_blocked
    return unless flags
    pbMessage(_INTL("A escada de serviço está fechada enquanto Lysandre guarda a recepção."))
  end

  def self.reception_post
    return floor_blocked unless floor_open?
    pbMessage(_INTL("A escada à frente desce às alas. A saída para o café fica atrás de você."))
  end

  def self.directory
    return unless floor_open?
    pbMessage(_INTL("Distribuição: alas a oeste e leste; elevador ao norte. A escada para a recepção fica ao sul."))
  end

  def self.lift_status
    local = flags
    return unless local
    return floor_blocked unless floor_open?
    if elevator_open?
      pbMessage(_INTL("Cabine liberada para B2. Use a porta para embarcar."))
    elsif wing_keys?(local)
      pbMessage(_INTL("As duas alas estão liberadas. Falta a chave da cabine mantida por Mable."))
    else
      pbMessage(_INTL("O elevador exige as credenciais dos terminais das duas alas."))
    end
  end

  def self.b2_sign
    return unless flags
    pbMessage(_INTL("Desembarque B2. A cabine sul pode subir sem chave."))
  end

  def self.sealed_post
    return unless flags
    pbMessage(_INTL("A passagem atrás deste posto continua lacrada. O retorno fica ao sul."))
  end

  def self.battle(key)
    local = flags
    name = TRAINERS[key]
    return false unless local && name && floor_open? && !won?(local, key)
    if key == :mable && !wing_keys?(local)
      pbMessage(_INTL("Mable: Sem liberar os dois terminais, você não chega à cabine."))
      return false
    end
    return false unless BlueKalosLaverreGym.native_win?(:BLUE_KALOS_LAB_SCIENTIST, name) &&
                        flags.equal?(local) && floor_open? && (key != :mable || wing_keys?(local))
    local["lysandre_wing_" + key.to_s + "_won"] = true
    if key == :mable
      pbMessage(_INTL("Mable deixou a chave no terminal ao fundo da ala."))
    end
    true
  end

  def self.take_key(side)
    local = flags
    info = WINGS[side]
    return false unless local && info && floor_open?
    receipt, guards = info
    if local[receipt] == true
      pbMessage(_INTL("A credencial desta ala já foi registrada."))
      return false
    end
    unless guards.all? { |key| won?(local, key) }
      pbMessage(_INTL("O terminal está bloqueado pela equipe desta ala."))
      return false
    end
    local[receipt] = true
    pbMessage(_INTL("Você registrou a chave de acesso desta ala."))
    true
  end

  def self.lift_key
    local = flags
    return false unless local && floor_open? && wing_keys?(local) && won?(local, :mable)
    return false if local[LIFT_KEY] == true
    # The key is a local elevator credential, not an interchangeable item
    # from Kanto or a change to the shared Bag catalogue.
    local[LIFT_KEY] = true
    pbMessage(_INTL("Você recolheu a chave do elevador. Volte à cabine para descer a B2."))
    true
  end
end
