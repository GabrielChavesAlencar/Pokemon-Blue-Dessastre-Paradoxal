# Optional after native V3 material registration has passed.
# Only new Paldea raid TM materials become non-holdable; canonical item behavior unchanged.
module MapIDPaldeaRaidMaterialHoldRestriction
  module HoldRule
    def can_hold?
      if MapIDPaldeaRaidMaterials.ready? && MapIDPaldeaRaidMaterials::REVERSE.key?(@id)
        return false
      end
      super
    end
  end
  def self.bind!
    return false unless defined?(MapIDPaldeaRaidMaterials) && MapIDPaldeaRaidMaterials.ready? &&
      defined?(GameData::Item) && GameData::Item.instance_methods.include?(:can_hold?)
    canonical=GameData::Item.try_get(:GIMMIGHOULCOIN)
    return false unless canonical
    before=canonical.can_hold?
    GameData::Item.prepend(HoldRule) unless GameData::Item.ancestors.include?(HoldRule)
    canonical.can_hold? == before &&
      MapIDPaldeaRaidMaterials::ITEM_MAP.values.all?{|id|
        row=GameData::Item.try_get(id)
        row && !row.can_hold? && !row.is_key_item? && !row.is_important?}
  end
end

