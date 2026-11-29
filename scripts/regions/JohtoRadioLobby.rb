# Original Goldenrod broadcast lobby. Other Pokégear menus are not patched.
module BlueJohtoRadioLobby
  CARD_KEYS = [:RADIOCARD, :BLUEJOHTORADIOCARD].freeze
  PROGRAMS = [
    ["Boletim da cidade", "Comunicado: O ginásio voltou a receber treinadores. Procure as três placas no chão."],
    ["Notícias da Rota 34", "A Creche Pokémon cuida de até dois Pokémon. Se encontrarem um ovo, passe lá com espaço na equipe."],
    ["Dicas de Johto", "Antes de usar um golpe fora de batalha, confira a insígnia e as ferramentas desta região."]
  ].freeze

  def self.context(map_id)
    return nil unless defined?(BlueJohtoGoldenrod) && $game_map && $game_map.map_id == map_id
    flags = BlueJohtoGoldenrod.progress
    flags if flags && flags["ilex_passed"]
  end

  def self.item(card)
    return nil unless CARD_KEYS.include?(card) && defined?(GameData::Item) &&
                      GameData::Item.respond_to?(:try_get)
    item = GameData::Item.try_get(card)
    item if item && item.respond_to?(:is_key_item?) && item.is_key_item?
  end

  def self.quiz(map_id, card)
    flags = context(map_id)
    return false unless flags
    unless item(card) && $bag && $bag.respond_to?(:has?)
      pbMessage(_INTL("Recepção: Os cartões ainda não chegaram. Volte mais tarde."))
      return false
    end
    if flags["goldenrod_radio_card_received"]
      pbMessage(_INTL("Recepção: Seu Cartão de Rádio está registrado. O terminal fica ao lado."))
      return false
    end
    # Reuse the legacy Blue question bank and completion flag. Existing
    # saves can receive their card without replaying a completed quiz.
    unless flags["goldenrod_radio_quiz"] || flags["goldenrod_radio_card_pending"]
      BlueJohtoGoldenrod::RADIO_QUESTIONS.each do |question, answers, correct|
        choice = pbMessage(_INTL(question), answers + [_INTL("Voltar")], answers.length)
        unless choice.is_a?(Integer) && choice == correct
          pbMessage(_INTL("Recepção: Você pode tentar outra vez quando quiser."))
          return false
        end
      end
      flags["goldenrod_radio_card_pending"] = true
    end
    unless $bag.has?(card) || pbReceiveItem(card) == true
      pbMessage(_INTL("Recepção: Reserve espaço na Bolsa. Não será preciso repetir o quiz."))
      return false
    end
    flags["goldenrod_radio_card_received"] = true
    flags["goldenrod_radio_quiz"] = true
    flags.delete("goldenrod_radio_card_pending")
    pbMessage(_INTL("Recepção: Cartão registrado! O terminal de programação está disponível."))
    true
  end

  def self.rules(map_id)
    return false unless context(map_id)
    pbMessage(_INTL("Para acessar o terminal, responda ao quiz, receba seu Cartão de Rádio e deixe-o na Bolsa."))
    true
  end

  def self.broadcast(map_id, card)
    flags = context(map_id)
    return false unless flags
    unless flags["goldenrod_radio_card_received"] && item(card) && $bag &&
           $bag.respond_to?(:has?) && $bag.has?(card)
      pbMessage(_INTL("Terminal: apresente seu Cartão de Rádio antes de escolher um programa."))
      return false
    end
    chosen = pbMessage(_INTL("Terminal da Rádio de Goldenrod"),
                       PROGRAMS.map { |row| _INTL(row[0]) } + [_INTL("Desligar")], PROGRAMS.length)
    return false unless chosen.is_a?(Integer) && chosen >= 0 && chosen < PROGRAMS.length
    pbMessage(_INTL(PROGRAMS[chosen][1]))
    true
  end
end
