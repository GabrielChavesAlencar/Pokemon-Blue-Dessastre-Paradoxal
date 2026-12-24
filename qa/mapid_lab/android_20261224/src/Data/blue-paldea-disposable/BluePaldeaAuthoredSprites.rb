# Paldea authored artwork overlay. Original graphics and manifest checks are unchanged.
module BluePaldeaAuthoredSprites
  CHARACTER_OWNERS = {
    [8063,2] => ["trainer_PALDEA_QA_CARMINE","BluePaldeaAuthor_Carmine",false],
    [8063,10] => ["trainer_PALDEA_QA_CARMINE","BluePaldeaAuthor_Carmine",false],
    [8080,2] => ["trainer_PALDEA_QA_CARMINE","BluePaldeaAuthor_Carmine",false],
    [8086,3] => ["trainer_PALDEA_QA_BB_CARMINE","BluePaldeaAuthor_Carmine",false],
    [8002,9] => ["PaldeaQAClavell","BluePaldeaAuthor_ClavellScarlet",true],
    [8031,10] => ["PaldeaQAClavell","BluePaldeaAuthor_ClavellScarlet",true],
    [8002,2] => ["trainer_PALDEA_QA_STAR_F","BluePaldeaAuthor_StarFScarlet",true],
    [8002,4] => ["trainer_PALDEA_QA_STAR_M","BluePaldeaAuthor_StarMScarlet",true]
  }.freeze
  FRONT_OWNERS = {
    [8063,:PALDEA_QA_CARMINE] => ["BluePaldeaAuthor_Carmine",false],
    [8080,:PALDEA_QA_CARMINE] => ["BluePaldeaAuthor_Carmine",false],
    [8086,:PALDEA_QA_BB_CARMINE] => ["BluePaldeaAuthor_Carmine",false],
    [8002,:PALDEA_QA_STAR_F] => ["BluePaldeaAuthor_StarFScarlet",true],
    [8002,:PALDEA_QA_STAR_M] => ["BluePaldeaAuthor_StarMScarlet",true]
  }.freeze
  def self.naranja?
    defined?(PaldeaOpeningAcademy) && defined?($PokemonGlobal) && $PokemonGlobal &&
      PaldeaOpeningAcademy.edition($PokemonGlobal)=="Naranja"
  end
  def self.charset(mid,owner,source,scarlet)
    row=CHARACTER_OWNERS[[mid,owner]]
    return source unless row && source==row[0] && (!row[2] || scarlet)
    row[1]
  end
  def self.portrait(mid,trainer_type,scarlet)
    row=FRONT_OWNERS[[mid,trainer_type]]
    return nil unless row && (!row[1] || scarlet)
    row[0]
  end
  module CharacterOwner
    def character_name
      base=super
      candidate=BluePaldeaAuthoredSprites.charset(map_id,id,base,BluePaldeaAuthoredSprites.naranja?)
      return base if candidate==base || !File.file?("Graphics/Characters/"+candidate+".png")
      candidate
    end
  end
  module FrontOwner
    def front_sprite_filename(tr_type)
      id=tr_type.respond_to?(:id) ? tr_type.id : tr_type
      candidate=BluePaldeaAuthoredSprites.portrait($game_map ? $game_map.map_id : nil,id,BluePaldeaAuthoredSprites.naranja?)
      if candidate
        path="Graphics/Trainers/"+candidate+".png"
        return path if File.file?(path)
      end
      super
    end
  end
  def self.install!
    Game_Event.prepend(CharacterOwner) unless Game_Event.ancestors.include?(CharacterOwner)
    GameData::TrainerType.singleton_class.prepend(FrontOwner) unless GameData::TrainerType.singleton_class.ancestors.include?(FrontOwner)
  end
end
