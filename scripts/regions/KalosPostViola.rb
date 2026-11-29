# Event-only runtime for the R04 / Lumiose Sul / Sycamore slice.
# No global hooks or load-on-start; readiness is supplied by a future installer.
module BlueKalosPostViola
  REGION = "KALOS".freeze
  BUG_BADGE = "BUG".freeze
  PARTNERS = [:BULBASAUR, :CHARMANDER, :SQUIRTLE].freeze
  TRAINER = :BLUE_KALOS_SYCAMORE
  READY_FILE = "Data/blue-kalos-post-viola-ready.txt".freeze
  READY_VALUE = "BLUE_KALOS_POST_VIOLA_V1_READY".freeze

  def self.r04_open?
    return false unless defined?(BlueKalosOpening) && defined?(BlueRegions)
    state = BlueKalosOpening.regional_state
    !!(state && state["achievements"].is_a?(Hash) &&
      state["achievements"][REGION].is_a?(Array) &&
      BlueRegions.local_achievements(state, REGION).include?(BUG_BADGE))
  end

  def self.r04_blocked
    return unless defined?(BlueKalosOpening) && BlueKalosOpening.regional_state
    pbMessage(_INTL("O portão da Rota 4 abre para quem conquistou a Insígnia Inseto de Viola."))
  end

  def self.ready?
    defined?(TrainerBattle) && TrainerBattle.respond_to?(:start) &&
      File.file?(READY_FILE) && !File.symlink?(READY_FILE) &&
      File.read(READY_FILE).strip == READY_VALUE
  rescue IOError, SystemCallError
    false
  end

  def self.sina
    return false unless r04_open?
    pbMessage(_INTL("Sina: Já viu um Flabébé nos jardins? Ele é do tipo Fada!"))
    true
  end

  def self.dexio
    return false unless r04_open?
    pbMessage(_INTL("Dexio: Vamos ao laboratório do Professor Sycamore. Fica na avenida sul de Lumiose."))
    true
  end

  def self.reception
    return false unless r04_open?
    pbMessage(_INTL("O Professor Sycamore está no fundo do laboratório. Siga pelo corredor central."))
    true
  end

  def self.choose_partner(flags)
    return false if flags.key?("sycamore_partner") || flags["sycamore_won"] != true
    if !defined?($player) || !$player || $player.party_full?
      pbMessage(_INTL("Sycamore: Abra espaço na equipe e volte para escolher seu parceiro."))
      return false
    end
    records = PARTNERS.map { |id| GameData::Species.try_get(id) }
    return false if records.any?(&:nil?)
    options = records.map(&:name) << _INTL("Escolher depois")
    choice = pbMessage(_INTL("Sycamore: Qual parceiro de Kanto você quer levar?"), options, -1)
    return false unless choice.is_a?(Integer) && choice.between?(0, PARTNERS.length - 1)
    return false unless pbConfirmMessage(_INTL("Escolher {1}?", records.fetch(choice).name))
    return false if $player.party_full?
    partner = PARTNERS.fetch(choice)
    return false unless pbAddPokemonSilent(partner, 10)
    flags["sycamore_partner"] = partner.to_s
    pbMessage(_INTL("Sycamore: Que este parceiro acompanhe suas descobertas!"))
    true
  end

  def self.sycamore
    return false unless r04_open?
    flags = BlueKalosOpening.flags
    return false unless flags
    if flags.key?("sycamore_partner")
      pbMessage(_INTL("Sycamore: Cuide bem do parceiro que você escolheu."))
      return false
    end
    unless flags["sycamore_won"] == true
      return false unless ready? && BlueKalosOpening.has_partner?
      pbMessage(_INTL("Sycamore: Uma boa batalha revela o vínculo entre treinador e Pokémon."))
      return false unless TrainerBattle.start(TRAINER, "Sycamore", 0) == true
      # The win is saved even when the Pokémon is collected later.
      flags["sycamore_won"] = true
    end
    choose_partner(flags)
  end
end
