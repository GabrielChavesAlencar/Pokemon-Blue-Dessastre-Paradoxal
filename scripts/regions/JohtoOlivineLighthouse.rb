# Introductory Olivine Lighthouse events only. No medicine, healing, gym,
# city transition, or automatic hooks in this slice.
module BlueJohtoOlivineLighthouse
  SAVE_KEY = "olivine_lighthouse_request_v1".freeze

  def self.progress
    return nil unless defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state
    flags = BlueJohtoPilot.progress
    return nil unless flags.is_a?(Hash)
    return nil if flags.key?(SAVE_KEY) && ![false, true].include?(flags[SAVE_KEY])
    flags
  end

  def self.requested?
    flags = progress
    !!(flags && flags[SAVE_KEY] == true)
  end

  def self.context(map_id)
    return nil unless map_id.is_a?(Integer) && $game_map && $game_map.map_id == map_id
    progress
  end

  def self.guide(map_id)
    return false unless context(map_id)
    pbMessage(_INTL("Vigia: A escada do meio leva à sala da luz. Jasmine está lá em cima cuidando de Amphy."))
    true
  end

  def self.jasmine(map_id)
    flags = context(map_id)
    return false unless flags
    if flags[SAVE_KEY] == true
      pbMessage(_INTL("Jasmine: Amphy continua precisando do remédio da farmácia de Cianwood. Vou ficar com ela."))
      return true
    end
    pbMessage(_INTL("Jasmine: Este é Amphy. A luz do farol vem da cauda dela, mas ela está doente."))
    pbMessage(_INTL("Jasmine: A farmácia de Cianwood prepara um remédio especial. Cianwood fica do outro lado do mar."))
    return false unless pbConfirmMessage(_INTL("Você pode procurar a farmácia para nós?"))
    flags = context(map_id)
    return false unless flags
    flags[SAVE_KEY] = true
    pbMessage(_INTL("Pedido anotado: procurar o remédio de Amphy na farmácia de Cianwood."))
    true
  end

  def self.ampharos(map_id)
    return false unless context(map_id)
    pbMessage(_INTL("Amphy abre os olhos por um instante. A luz em sua cauda mal brilha."))
    true
  end

  def self.log(map_id)
    flags = context(map_id)
    return false unless flags
    pbMessage(_INTL("Diário do farol: luz baixa enquanto Amphy descansa."))
    if flags[SAVE_KEY] == true
      pbMessage(_INTL("Lembrete: procurar a farmácia de Cianwood; voltar ao farol com o remédio."))
    end
    true
  end
end
