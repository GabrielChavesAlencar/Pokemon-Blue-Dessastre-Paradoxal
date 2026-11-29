# Patient-specific prescription only: no healing, item use, rebate, sale or reissue.
module BlueJohtoCianwoodPharmacy
  ITEM = :SECRETPOTION
  RECEIPT = "cianwood_amphy_prescription_issued_v1".freeze

  def self.progress
    return nil unless defined?(BlueJohtoOlivineLighthouse)
    flags = BlueJohtoOlivineLighthouse.progress
    return nil unless flags.is_a?(Hash)
    return nil if flags.key?(RECEIPT) && ![true, false].include?(flags[RECEIPT])
    flags
  end

  def self.context(map_id)
    return nil unless map_id.is_a?(Integer) && $game_map && $game_map.map_id == map_id
    progress
  end

  def self.valid_item?
    return false unless defined?(GameData::Item) && GameData::Item.respond_to?(:try_get)
    item = GameData::Item.try_get(ITEM)
    return false unless item && item.respond_to?(:is_key_item?) && item.is_key_item? &&
                        item.respond_to?(:price) && item.price == 0
    return false if item.respond_to?(:field_use) && item.field_use != 0
    return false if item.respond_to?(:battle_use) && item.battle_use != 0
    true
  end

  def self.in_bag?
    $bag && $bag.respond_to?(:has?) && $bag.has?(ITEM)
  end

  def self.issued?
    flags = progress
    !!(flags && flags[RECEIPT] == true && BlueJohtoOlivineLighthouse.requested?)
  end

  # A later patient return must require both the native item and the original
  # pharmacist receipt. Bag possession alone is not a legitimate prescription.
  def self.carries_prescription?
    !!(issued? && valid_item? && in_bag?)
  end

  def self.guide(map_id)
    return false unless context(map_id)
    pbMessage(_INTL("Farmácia de Cianwood: Remédios especiais são preparados para cada paciente."))
    true
  end

  def self.dispense(map_id)
    flags = context(map_id)
    return false unless flags
    unless BlueJohtoOlivineLighthouse.requested?
      pbMessage(_INTL("Farmacêutico: Para preparar um remédio especial, preciso saber quem está doente."))
      return false
    end
    if flags[RECEIPT] == true
      pbMessage(_INTL("Farmacêutico: Já anotei a entrega da dose para Amphy. Não preparei outra."))
      return false
    end
    unless valid_item? && $bag && $bag.respond_to?(:has?)
      pbMessage(_INTL("Farmacêutico: A dose de Amphy não está disponível agora."))
      return false
    end
    if in_bag?
      pbMessage(_INTL("Farmacêutico: Já há um frasco na sua Bolsa que não corresponde ao meu registro. Não vou acrescentar outro."))
      return false
    end
    return false unless pbConfirmMessage(_INTL("Farmacêutico: Esta dose é para Amphy. Quer levá-la a Jasmine?"))
    flags = context(map_id)
    return false unless flags && flags[RECEIPT] != true &&
                        BlueJohtoOlivineLighthouse.requested? && valid_item? &&
                        $bag && $bag.respond_to?(:has?) && !in_bag?
    unless pbReceiveItem(ITEM, 1) == true && in_bag?
      pbMessage(_INTL("Farmacêutico: A dose fica aqui até você poder recebê-la."))
      return false
    end
    flags[RECEIPT] = true
    pbMessage(_INTL("Farmacêutico: Entregue o frasco diretamente a Jasmine no farol de Olivine."))
    true
  end
end
