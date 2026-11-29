# Local script callbacks. They do not register hooks, grant a global item,
# or open the unfinished western half of Route 7.
module BlueKalosCamphrier
  def self.flags
    return nil unless defined?(BlueKalosOpening) && defined?(BlueKalosPostViola) &&
                      BlueKalosPostViola.r04_open?
    BlueKalosOpening.flags
  end

  def self.r05_open?
    local = flags
    !!(local && local["sycamore_won"] == true &&
      %w[BULBASAUR CHARMANDER SQUIRTLE].include?(local["sycamore_partner"]))
  end

  def self.r05_blocked
    return unless flags
    pbMessage(_INTL("Visite o laboratório de Sycamore e escolha o seu parceiro antes de sair para Camphrier."))
  end

  def self.find_castle
    return unless r05_open?
    pbMessage(_INTL("O Castelo Shabboneau fica atrás das muralhas, no lado norte da vila."))
  end

  def self.keeper
    local = flags
    return false unless local && r05_open?
    if local["palace_flute_loan"] == true
      pbMessage(_INTL("Guardião: Você encontrou a Flauta Poké. Guarde-a para quando a ponte puder ser reaberta."))
    else
      pbMessage(_INTL("Guardião: A flauta que acorda Snorlax está no Palácio Parfum. Pegue o desvio pela Rota 6."))
      local["shabboneau_briefed"] = true
    end
    true
  end

  def self.r06_open?
    local = flags
    !!(local && r05_open? && local["shabboneau_briefed"] == true)
  end

  def self.r06_blocked
    return unless flags
    pbMessage(_INTL("Converse com o guardião no Castelo Shabboneau antes de visitar o Palácio Parfum."))
  end

  def self.bridge_sign
    return unless r05_open?
    pbMessage(_INTL("A ponte está fechada. Volte para Camphrier ou siga pelo desvio do palácio."))
  end

  def self.shauna(post)
    local = flags
    return false unless local && r06_open? && [:west, :east].include?(post)
    return false if local["furfrou_found"] == true
    side = post.to_s
    if local["furfrou_stage"] == "north"
      hint = _INTL("Shauna: Ele foi para a passagem norte! Deixe-me no posto leste e aproxime-se pelo oeste.")
    else
      hint = _INTL("Shauna: Deixe-me no posto oeste e aproxime-se das pegadas pelo leste.")
    end
    return false unless pbConfirmMessage(_INTL("{1}\nPedir para Shauna guardar este posto?", hint))
    local["furfrou_post"] = side
    local["furfrou_stage"] = "middle" unless local["furfrou_stage"] == "north"
    pbMessage(_INTL("Shauna: Vou ficar aqui. Vá pela outra passagem."))
    true
  end

  def self.tracks(side)
    local = flags
    return false unless local && r06_open? && [:west, :east].include?(side)
    if local["furfrou_found"] == true
      pbMessage(_INTL("As pegadas terminam aqui. Furfrou voltou para casa."))
      return false
    end
    case [local["furfrou_stage"], local["furfrou_post"], side]
    when ["middle", "west", :east]
      local["furfrou_stage"] = "north"
      local.delete("furfrou_post")
      pbMessage(_INTL("Furfrou correu para a passagem norte. Combine com Shauna um novo posto."))
    when ["north", "east", :west]
      local["furfrou_found"] = true
      local.delete("furfrou_stage")
      local.delete("furfrou_post")
      pbMessage(_INTL("As duas saídas estão fechadas. Shauna alcançou Furfrou! Fale com o mordomo perto da entrada."))
    else
      pbMessage(_INTL("Furfrou ainda tem uma passagem livre. Fale com Shauna em um dos dois postos."))
      return false
    end
    true
  end

  def self.butler
    local = flags
    return false unless local && r06_open?
    if local["palace_flute_loan"] == true
      pbMessage(_INTL("Mordomo: A flauta está emprestada para o guardião de Shabboneau."))
      return false
    elsif local["furfrou_found"] != true
      pbMessage(_INTL("Mordomo: Ajude Shauna a encontrar Furfrou no labirinto do jardim."))
      return false
    end
    # Story-owned receipt, not a global Bag item or a substitute for the
    # unimplemented Snorlax encounter.
    pbMessage(_INTL("Mordomo: Obrigado por encontrar Furfrou. Empresto a Flauta Poké ao guardião de Shabboneau."))
    local["palace_flute_loan"] = true
    true
  end
end
