# The port is a local staffed service, not a transport unlock.
module BlueJohtoOlivineServices
  MART = [:POKEBALL, :GREATBALL, :SUPERPOTION, :ANTIDOTE, :AWAKENING, :REPEL].freeze
  CAFE = [:FRESHWATER, :SODAPOP, :LEMONADE].freeze

  def self.local?(map_id)
    map_id.is_a?(Integer) && $game_map && $game_map.map_id == map_id &&
      defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state
  end

  def self.heal(map_id)
    return false unless local?(map_id) && $player && !$player.party.empty? &&
                        BlueJohtoPilot.respond_to?(:heal)
    return false unless pbConfirmMessage(_INTL("Enfermeira: Quer que eu cuide dos seus Pokémon?"))
    return false unless local?(map_id)
    BlueJohtoPilot.heal
    true
  end

  def self.pc(map_id)
    return false unless local?(map_id) && defined?(pbPokeCenterPC)
    # Keep the native menu and existing region storage policy.
    pbPokeCenterPC
    true
  end

  def self.shop(map_id, stock)
    return false unless local?(map_id) && defined?(pbPokemonMart) &&
                        defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    valid_stock = stock.all? do |id|
      item = GameData::Item.try_get(id)
      item && item.respond_to?(:price) && item.price.is_a?(Numeric) && item.price.positive? &&
        (!item.respond_to?(:is_key_item?) || !item.is_key_item?)
    end
    return false unless valid_stock
    pbPokemonMart(stock.dup)
    true
  end

  def self.mart(map_id)
    shop(map_id, MART)
  end

  def self.cafe(map_id)
    shop(map_id, CAFE)
  end

  def self.mart_board(map_id)
    return false unless local?(map_id)
    pbMessage(_INTL("Poké Mart: Equipamento para a trilha e para a travessia costeira."))
    true
  end

  def self.sailor(map_id)
    return false unless local?(map_id)
    pbMessage(_INTL("Marinheira: Para chegar a Cianwood, siga pela costa a oeste. Sem a habilitação e um Pokémon com Surf, não entre no mar."))
    true
  end

  def self.port_clerk(map_id)
    return false unless local?(map_id)
    pbMessage(_INTL("Atendente: O terminal está aberto para informações. Não há embarque no S.S. Aqua neste momento."))
    true
  end

  def self.port_board(map_id)
    return false unless local?(map_id)
    pbMessage(_INTL("Quadro do Porto: S.S. Aqua sem partidas anunciadas. Não é necessário bilhete para sair do terminal."))
    true
  end

  def self.port_dock(map_id)
    return false unless local?(map_id)
    pbMessage(_INTL("Área de embarque fechada. Para voltar à cidade, use a saída ao sul."))
    true
  end
end
