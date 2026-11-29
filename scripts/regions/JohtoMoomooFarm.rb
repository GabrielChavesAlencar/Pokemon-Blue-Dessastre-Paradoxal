# Optional authored Route 39 service; no global hooks or legacy story gates.
module BlueJohtoMoomooFarm
  SAVE_KEY = "route39_moomoo_farm_v1".freeze
  TARGET = 7
  BERRY = :ORANBERRY
  MILK = :MOOMOOMILK

  def self.state(map_id, create = false)
    return nil unless $game_map && $game_map.map_id == map_id &&
                      defined?(BlueJohtoPilot) && BlueJohtoPilot.regional_state
    progress = BlueJohtoPilot.progress
    return nil unless progress.is_a?(Hash)
    data = progress[SAVE_KEY]
    unless progress.key?(SAVE_KEY)
      return {"fed" => 0, "gift" => false} unless create
      return progress[SAVE_KEY] = {"fed" => 0, "gift" => false}
    end
    return nil unless data.is_a?(Hash) && data["fed"].is_a?(Integer) &&
                      (0..TARGET).cover?(data["fed"]) && [true, false].include?(data["gift"]) &&
                      (!data["gift"] || data["fed"] == TARGET)
    data
  end

  def self.item(id)
    return nil unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    GameData::Item.try_get(id)
  end

  def self.keeper(map_id)
    data = state(map_id)
    return false unless data
    remaining = TARGET - data["fed"]
    if remaining == 0
      pbMessage(_INTL("Cuidadora: Ela voltou a comer e está bem. A venda de leite reabriu."))
    else
      pbMessage(_INTL("Cuidadora: Miltank está sem forças. Pode oferecer Oran Berries direto a ela. Faltam {1}.", remaining))
    end
    true
  end

  def self.feed(map_id)
    data = state(map_id)
    return false unless data
    if data["fed"] >= TARGET
      pbMessage(_INTL("Miltank está de pé e cheia de energia."))
      return true
    end
    return false unless item(BERRY) && $bag && $bag.respond_to?(:has?) && $bag.respond_to?(:remove)
    unless $bag.has?(BERRY)
      pbMessage(_INTL("Miltank cheirou sua mão. Você não tem Oran Berries na Bolsa."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Dar uma Oran Berry para Miltank?"))
    data = state(map_id, true)
    return false unless data && data["fed"] < TARGET && $bag.remove(BERRY, 1) == true
    data["fed"] += 1
    if data["fed"] == TARGET
      pbMessage(_INTL("Miltank se levantou sozinha! Fale com o atendente para buscar seu agradecimento."))
    else
      pbMessage(_INTL("Miltank comeu a Oran Berry. Faltam {1} para sua recuperação.", TARGET - data["fed"]))
    end
    true
  end

  def self.vendor(map_id)
    data = state(map_id)
    return false unless data
    if data["fed"] < TARGET
      pbMessage(_INTL("Atendente: Fechamos a venda até Miltank se recuperar. A cuidadora sabe do que ela precisa."))
      return false
    end
    milk = item(MILK)
    return false unless milk
    unless data["gift"]
      return false unless pbConfirmMessage(_INTL("Atendente: Aceita uma garrafa de leite como agradecimento?"))
      data = state(map_id)
      return false unless data && !data["gift"] && data["fed"] == TARGET
      unless pbReceiveItem(MILK) == true
        pbMessage(_INTL("Atendente: Guardarei sua garrafa para quando houver espaço na Bolsa."))
        return false
      end
      data["gift"] = true
      return true
    end
    return false unless milk.respond_to?(:price) && milk.price.is_a?(Numeric) && milk.price.positive?
    pbPokemonMart([MILK])
    true
  end
end
