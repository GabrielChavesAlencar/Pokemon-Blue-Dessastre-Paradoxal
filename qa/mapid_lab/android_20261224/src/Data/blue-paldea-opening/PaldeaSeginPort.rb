# Disposable candidate only. Does not register Gym/other Star maps or save data.
module PaldeaSeginPort
  MAP = 8058
  OWNER = 3
  ACTOR = "Paldea: Starfall segin boss [QA]".freeze
  FIELD = "trainer_MAPID_STAR_GIACOMO".freeze
  DONOR_FIELD = "trainer_PALDEA_QA_STAR_M".freeze
  module Actor
    def read_owned_map(id, &reader)
      raw = super
      return raw unless id == MAP
      event=raw.events[OWNER]
      raise "Segin boss event differs" unless event && event.name == ACTOR &&
         [event.x,event.y]==[7,6] && event.pages.length==1
      gfx=event.pages.fetch(0).graphic
      raise "Segin field graphic differs" unless [DONOR_FIELD,FIELD].include?(gfx.character_name)
      gfx.character_name=FIELD
      raw
    end
  end
  def self.mount!
    return false unless BluePocoPaldeaNative.active?(MAP) &&
      BluePocoPaldeaNative.active?(8018) && defined?(PaldeaStarfall) &&
      pbResolveBitmap("Graphics/Characters/#{FIELD}") &&
      pbResolveBitmap("Graphics/Trainers/MAPID_STAR_GIACOMO")
    klass=BluePocoPaldeaNative.singleton_class
    klass.prepend(Actor) unless klass.ancestors.include?(Actor)
    true
  end
end
