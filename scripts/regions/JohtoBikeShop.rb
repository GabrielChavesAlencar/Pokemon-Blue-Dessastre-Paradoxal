# A real native Bicycle loan with original local interactions, not a vehicle override.
module BlueJohtoBikeShop
  ITEM = :BICYCLE

  def self.context(map_id)
    return nil unless defined?(BlueJohtoGoldenrod) && $game_map && $game_map.map_id == map_id
    flags = BlueJohtoGoldenrod.progress
    flags if flags && flags["ilex_passed"]
  end

  def self.available_item?
    return false unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    data = GameData::Item.try_get(ITEM)
    data && data.respond_to?(:is_key_item?) && data.is_key_item?
  end

  def self.borrow(map_id)
    flags = context(map_id)
    return false unless flags && $bag && $bag.respond_to?(:has?)
    if $bag.has?(ITEM)
      pbMessage(_INTL("Já tem uma bicicleta! Abra a Bolsa na rua para usar a sua."))
      return false
    end
    if flags["goldenrod_bicycle_received"]
      pbMessage(_INTL("A bicicleta que emprestei continua com você. Confira seus itens guardados."))
      return false
    end
    unless available_item?
      pbMessage(_INTL("As bicicletas ainda não estão disponíveis. Volte mais tarde."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Quer uma bicicleta emprestada? Não precisa pagar."))
    unless pbReceiveItem(ITEM) == true && $bag.has?(ITEM)
      pbMessage(_INTL("O empréstimo fica para quando você tiver espaço na Bolsa."))
      return false
    end
    flags["goldenrod_bicycle_received"] = true
    pbMessage(_INTL("A bicicleta é sua enquanto viaja. Use-a nas ruas em que é permitido pedalar."))
    true
  end

  def self.guide(map_id)
    return false unless context(map_id)
    pbMessage(_INTL("Dica da oficina: use Bicicleta na Bolsa. O próprio jogo indica onde não é permitido pedalar."))
    true
  end
end
