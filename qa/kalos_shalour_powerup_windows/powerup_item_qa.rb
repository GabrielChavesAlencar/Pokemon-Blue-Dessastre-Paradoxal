# Detached runner candidate. Never inherently writes a PBS file, item database or save.
module KalosShalourPowerUpItemQA
  ID=:BLUE_KALOS_TM98_POWERUPPUNCH
  FIELDS={
    id: ID, real_name: "MT98 (Kalos)", real_name_plural: "MT98 (Kalos)",
    pocket: 9, price: 0, sell_price: 0, field_use: 5, battle_use: 0,
    consumable: true, move: :POWERUPPUNCH,
    real_description: "Máquina de QA de Shalour para Power-Up Punch."
  }.freeze

  def self.install
    raise "Detached Power-Up QA key collision" if GameData::Item.exists?(ID)
    raise "Missing original Power-Up Punch move" unless GameData::Move.exists?(:POWERUPPUNCH)
    GameData::Item.register(FIELDS.dup)
    result=GameData::Item.get(ID)
    unless result.id==ID && result.move==:POWERUPPUNCH && result.field_use==5 &&
           result.consumable && result.is_TR?
      rollback(result)
      raise "Detached Power-Up QA machine schema mismatch"
    end
    result
  end

  def self.rollback(instance)
    raise "Detached Power-Up QA ownership drift" unless GameData::Item::DATA[ID].equal?(instance)
    GameData::Item::DATA.delete(ID)
    raise "Detached Power-Up QA rollback failed" if GameData::Item.exists?(ID)
  end
end
