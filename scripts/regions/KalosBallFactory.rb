# Opt-in factory crisis. No map installation, other-region state or route unlocking.
module BlueKalosBallFactory
  READY_FILE = "Data/blue-kalos-ball-factory-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_BALL_FACTORY_V1_READY".freeze
  PREFIX = "kalos_factory_".freeze
  GRUNTS = [:dock, :assembly, :packing, :dispatch].freeze
  TRAINERS = {
    dock: [:BLUE_KALOS_FACTORY_GRUNT_M, "Doca"],
    assembly: [:BLUE_KALOS_FACTORY_GRUNT_M, "Esteira"],
    packing: [:BLUE_KALOS_FACTORY_GRUNT_F, "Embalagem"],
    dispatch: [:BLUE_KALOS_FACTORY_GRUNT_F, "Expedicao"],
    admin: [:BLUE_KALOS_FACTORY_ADMIN, "Comando"],
    celosia: [:BLUE_KALOS_FACTORY_SCIENTIST, "Celosia"],
    bryony: [:BLUE_KALOS_FACTORY_SCIENTIST, "Bryony"]
  }.freeze
  REWARDS = {MASTERBALL: "master_ball_given", BIGNUGGET: "big_nugget_given"}.freeze

  def self.flags
    return nil unless defined?(BlueKalosLaverreGym)
    BlueKalosLaverreGym.flags
  end

  def self.ready?
    File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.factory_open?
    !!(flags && ready? && BlueKalosLaverreGym.gym_open? && BlueKalosLaverreGym.fairy_open?)
  end

  def self.won?(local, key)
    local[PREFIX + key.to_s + "_won"] == true
  end

  def self.office_open?
    local = flags
    !!(local && factory_open? && GRUNTS.all? { |key| won?(local, key) })
  end

  def self.combat_complete?
    local = flags
    !!(local && office_open? && [:admin, :celosia, :bryony].all? { |key| won?(local, key) })
  end

  # Later source can consult this proof without this lot opening any route.
  def self.factory_safe?
    local = flags
    !!(local && combat_complete? && local[PREFIX + "restored"] == true)
  end

  def self.factory_blocked
    return unless flags
    pbMessage(_INTL("A segurança só admite quem venceu Valerie e recebeu a Insígnia Fada em Kalos."))
  end

  def self.office_blocked
    local = flags
    return unless local
    return factory_blocked unless factory_open?
    count = GRUNTS.count { |key| won?(local, key) }
    pbMessage(_INTL("O escritório continua tomado. Recrutas vencidos na produção: {1}/{2}.", count, GRUNTS.size))
  end

  def self.district_sign
    return unless flags
    pbMessage(_INTL("Praça de Laverre. Clube e Centro Pokémon na praça; ginásio e fábrica ao norte. A passagem a leste continua fechada."))
  end

  def self.yard_status
    return unless factory_open?
    if factory_safe?
      pbMessage(_INTL("A presidência confirmou a retomada da fábrica. A saída para Laverre está livre."))
    else
      pbMessage(_INTL("Produção parada: a Equipe Flare tomou as máquinas. A saída ao sul leva de volta a Laverre."))
    end
  end

  def self.floor_status
    return unless factory_open?
    return yard_status if factory_safe?
    return office_blocked unless office_open?
    pbMessage(_INTL("A produção está livre dos recrutas. O último bloqueio está no escritório da presidência."))
  end

  def self.battle(key)
    local = flags
    info = TRAINERS[key]
    return false unless local && info && factory_open?
    if won?(local, key)
      pbMessage(_INTL("Este posto da Equipe Flare foi neutralizado."))
      return false
    end
    unless GRUNTS.include?(key)
      return office_blocked unless office_open?
      if key != :admin && !won?(local, :admin)
        pbMessage(_INTL("A administradora está protegendo a sala das cientistas."))
        return false
      end
    end
    # Reuse the proven native single-battle path. The two scientists are
    # separate battles in this adaptation; there is no saved partner mutation.
    return false unless BlueKalosLaverreGym.native_win?(*info) && flags.equal?(local) && factory_open?
    local[PREFIX + key.to_s + "_won"] = true
    if combat_complete?
      pbMessage(_INTL("A equipe da fábrica pode sair do abrigo. Fale com a presidência para retomar a produção."))
    end
    true
  end

  def self.president
    local = flags
    return false unless local && factory_open?
    unless combat_complete?
      pbMessage(_INTL("Presidente: A Flare ainda está ocupando o escritório. A produção não pode voltar."))
      return false
    end
    unless factory_safe?
      local[PREFIX + "restored"] = true
      pbMessage(_INTL("Presidente: A fábrica está segura. Vou retomar a produção e agradecer com dois presentes."))
    end
    given_now = false
    pending = false
    REWARDS.each do |item, receipt|
      next if local[PREFIX + receipt] == true
      return given_now unless flags.equal?(local) && factory_safe?
      if GameData::Item.try_get(item) && pbReceiveItem(item)
        local[PREFIX + receipt] = true
        given_now = true
      else
        pending = true
      end
    end
    if pending
      pbMessage(_INTL("Presidente: O que não coube fica guardado aqui. Volte com espaço na mochila."))
    elsif !given_now
      pbMessage(_INTL("Presidente: A fábrica já voltou ao trabalho, e você recebeu os dois presentes."))
    end
    given_now
  end
end
