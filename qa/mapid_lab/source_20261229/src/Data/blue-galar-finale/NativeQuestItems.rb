# encoding: UTF-8
# Native optional League Card/Sonia Book representation where engine has no
# existing corresponding item. This is a 2D adaptation, no new currency.
module MapIDGalarFinale
  module NativeQuestItems
    ITEMS={
      SONIASBOOK:"Livro de Sonia",
      RARELEAGUECARD_MILO:"Cartão raro de Milo",
      RARELEAGUECARD_NESSA:"Cartão raro de Nessa",
      RARELEAGUECARD_KABU:"Cartão raro de Kabu",
      RARELEAGUECARD_STOW:"Cartão raro do líder de Stow",
      RARELEAGUECARD_BEDE:"Cartão raro de Bede",
      RARELEAGUECARD_OPAL:"Cartão raro de Opal",
      RARELEAGUECARD_CIRCHESTER:"Cartão raro do líder de Circhester",
      RARELEAGUECARD_RAIHAN:"Cartão raro de Raihan"
    }.freeze
    def self.bind!
      donor=[:TOWNMAP,:BICYCLE,:OLDROD].map{|id|GameData::Item.try_get(id)}.compact.find{|i|i.is_key_item?}
      raise "No native key item donor" unless donor
      ITEMS.each do |id,label|
        current=GameData::Item.try_get(id)
        if current
          raise "Existing non-key item collision #{id}" unless current.is_key_item?
          next
        end
        GameData::Item.register(id:id,real_name:label,real_name_plural:label,
          real_description:"Recordação da jornada em Galar.",pocket:donor.pocket,
          price:0,sell_price:0,consumable:false,show_quantity:false,field_use:0,battle_use:0,
          flags:["KeyItem","GalarFinale"])
        added=GameData::Item.try_get(id)
        raise "Native key item register failed #{id}" unless added && added.is_key_item? && added.pocket==donor.pocket
      end
      true
    end
  end
end
