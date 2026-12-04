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

  SYCAMORE_CONTACT = [5071, 302, "KALOS_PROF_SYCAMORE", 10, 3].freeze

  def self.sycamore_contact
    return nil unless r04_open?
    state, local = BlueKalosOpening.regional_state, BlueKalosOpening.flags
    map, actor, player = $game_map, $game_player, $player
    return nil unless state && local && map && map.respond_to?(:map_id) &&
                      map.respond_to?(:events) && actor && actor.respond_to?(:pbFacingEvent) &&
                      player && player.respond_to?(:party_full?) && player.respond_to?(:party) &&
                      player.party.is_a?(Array)
    high_id, number, name, x, y = SYCAMORE_CONTACT
    id = map.map_id
    return nil unless id.is_a?(Integer) && (id.between?(1, 999) || id == high_id)
    events = map.events
    return nil unless events.is_a?(Hash)
    event = events[number]
    return nil unless event && event.id == number && event.map_id == id && event.name == name &&
                      [event.x, event.y] == [x, y] && actor.pbFacingEvent(true).equal?(event) &&
                      event.respond_to?(:list) && event.list.is_a?(Array)
    commands = event.list.map { |command| [command.code, command.parameters] }
    return nil unless commands == [[355, ["BlueKalosPostViola.sycamore"]], [0, []]]
    [state, local, map, actor, player, player.party, event]
  end

  def self.same_sycamore_contact?(original)
    active = sycamore_contact
    active && active.zip(original).all? { |now, first| now.equal?(first) }
  end

  def self.partner_selection_live?(context)
    _, flags, _, _, player = context
    !!(same_sycamore_contact?(context) && flags["sycamore_won"] == true &&
       !flags.key?("sycamore_partner") && !player.party_full?)
  end

  def self.choose_partner(context)
    _, flags, _, _, player, party = context
    return false unless same_sycamore_contact?(context) && !flags.key?("sycamore_partner") &&
                        flags["sycamore_won"] == true
    if player.party_full?
      pbMessage(_INTL("Sycamore: Abra espaço na equipe e volte para escolher seu parceiro."))
      return false
    end
    records = PARTNERS.map { |id| GameData::Species.try_get(id) }
    return false if records.any?(&:nil?)
    options = records.map(&:name) << _INTL("Escolher depois")
    choice = pbMessage(_INTL("Sycamore: Qual parceiro de Kanto você quer levar?"), options, -1)
    return false unless choice.is_a?(Integer) && choice.between?(0, PARTNERS.length - 1) &&
                        partner_selection_live?(context)
    return false unless pbConfirmMessage(_INTL("Escolher {1}?", records.fetch(choice).name))
    return false unless partner_selection_live?(context)
    partner = PARTNERS.fetch(choice)
    before = party.dup
    return false unless pbAddPokemonSilent(partner, 10)
    received = party.last
    return false unless same_sycamore_contact?(context) && flags["sycamore_won"] == true &&
                        !flags.key?("sycamore_partner") && party.size == before.size + 1 &&
                        before.each_with_index.all? { |member, index| party[index].equal?(member) } &&
                        before.none? { |member| member.equal?(received) } &&
                        received && received.respond_to?(:species) && received.species == partner
    flags["sycamore_partner"] = partner.to_s
    pbMessage(_INTL("Sycamore: Que este parceiro acompanhe suas descobertas!"))
    true
  end
  private_class_method :choose_partner, :partner_selection_live?

  def self.sycamore
    return false if @sycamore_active
    context = sycamore_contact
    return false unless context
    _, flags = context
    @sycamore_active = true
    begin
      if flags.key?("sycamore_partner")
        pbMessage(_INTL("Sycamore: Cuide bem do parceiro que você escolheu."))
        return false
      end
      unless flags["sycamore_won"] == true
        return false unless ready? && BlueKalosOpening.has_partner?
        pbMessage(_INTL("Sycamore: Uma boa batalha revela o vínculo entre treinador e Pokémon."))
        return false unless same_sycamore_contact?(context) && ready? &&
                            BlueKalosOpening.has_partner? && flags["sycamore_won"] != true
        return false unless TrainerBattle.start(TRAINER, "Sycamore", 0) == true &&
                            same_sycamore_contact?(context)
        # The win survives declining, or collecting the partner later.
        flags["sycamore_won"] = true
      end
      choose_partner(context)
    ensure
      @sycamore_active = false
    end
  end
end
