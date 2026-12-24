# QA source fragment only; no activation or global table changes at load.
module BlueKantoRocketCatalog
  ROWS=[["BLUE_KANTO_ROCKET", "Grunt", 7, "Dang!", [["RATICATE", 20, []], ["ZUBAT", 20, []]]], ["BLUE_KANTO_ROCKET", "Grunt", 15, "Why...?", [["GRIMER", 22, []], ["KOFFING", 22, []]]], ["BLUE_KANTO_ROCKET", "Grunt", 12, "I can't do it!", [["GRIMER", 20, []], ["KOFFING", 20, []], ["KOFFING", 20, []]]], ["BLUE_KANTO_ROCKET", "Grunt", 11, "This won't do!", [["RATTATA", 19, []], ["RATICATE", 19, []], ["RATICATE", 19, []], ["RATTATA", 19, []]]], ["BLUE_KANTO_ROCKET", "Grunt", 8, "Boom!", [["RATICATE", 21, []], ["RATICATE", 21, []]]], ["BLUE_KANTO_ROCKET", "Grunt", 9, "Oww! Beaten!", [["DROWZEE", 21, []], ["MACHOP", 21, []]]], ["BLUE_KANTO_ROCKET", "Grunt", 10, "I surrender!", [["ZUBAT", 17, []], ["KOFFING", 17, []], ["GRIMER", 17, []], ["ZUBAT", 17, []], ["RATICATE", 17, []]]], ["BLUE_KANTO_ROCKET", "Grunt", 13, "Oof! Taken down!", [["RATTATA", 20, []], ["RATICATE", 20, []], ["DROWZEE", 20, []]]], ["BLUE_KANTO_ROCKET", "Grunt", 40, "What? I lost? No!", [["MACHOP", 21, []], ["MACHOP", 21, []]]], ["BLUE_KANTO_ROCKET", "Grunt", 14, "No!", [["KOFFING", 21, []], ["ZUBAT", 21, []]]], ["BLUE_KANTO_ROCKET", "Grunt", 16, "Burned again!", [["SANDSHREW", 23, []], ["SANDSLASH", 23, []], ["EKANS", 23, []]]], ["BLUE_KANTO_ROCKET", "Grunt", 17, "Ayaya!", [["EKANS", 23, []], ["SANDSHREW", 23, []], ["ARBOK", 23, []]]], ["BLUE_KANTO_ROCKETBOSS", "Giovanni", 1, "WHAT! This can't be!", [["ONIX", 25, ["ROCKTHROW", "RAGE", "BIND", "HARDEN"]], ["RHYHORN", 24, ["STOMP", "FURYATTACK", "SCARYFACE", "TAILWHIP"]], ["KANGASKHAN", 29, ["MEGAPUNCH", "BITE", "FAKEOUT", "TAILWHIP"]]]]].freeze

  def self.build
    return nil unless defined?(GameData::Trainer) && defined?(GameData::Item)
    scope=GameData::Item.try_get(:SILPHSCOPE)
    return nil unless scope && scope.pocket==8 && scope.has_flag?("KeyItem") &&
                      !GameData::Item.exists?(:LIFTKEY)
    rows=ROWS.map do |kind,name,version,lose,party|
      type=kind.to_sym
      key=[type,name,version]
      raise "owned trainer class missing" unless GameData::TrainerType.exists?(type)
      raise "trainer slot already owned" if GameData::Trainer::DATA.key?(key)
      pokemon=party.map do |spec,level,learn|
        id=spec.to_sym
        raise "absent species #{id}" unless GameData::Species.exists?(id)
        entry={species:id,level:level}
        unless learn.empty?
          moves=learn.map(&:to_sym)
          raise "absent move" unless moves.all?{|move|GameData::Move.exists?(move)}
          entry[:moves]=moves
        end
        entry
      end
      {id:key,trainer_type:type,real_name:name,version:version,real_lose_text:lose,pokemon:pokemon}
    end
    key={id: :LIFTKEY,real_name:"Chave do Elevador",real_name_plural:"Chaves do Elevador",
         pocket:scope.pocket,price:0,sell_price:0,consumable:false,show_quantity:false,
         field_use:0,battle_use:0,flags:["KeyItem"],real_description:"A chave do elevador do esconderijo da Equipe Rocket."}
    [rows,key]
  rescue StandardError
    nil
  end
end
