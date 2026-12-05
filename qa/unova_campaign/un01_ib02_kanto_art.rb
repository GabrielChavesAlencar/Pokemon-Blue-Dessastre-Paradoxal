# A visual alias for Unova's private BW1 package; trainer identity stays BW1.
module BlueUnovaKantoPlaceholders
  PORTRAITS={
    :UNOVAIAN_B1W1_BIANCA=>"KANTOIAN_FRLG_LASS",
    :UNOVAIAN_B1W1_CHEREN=>"KANTOIAN_LGPE_SUPER_NERD"
  }.freeze

  module Portraits
    def front_sprite_filename(tr_type)
      id=tr_type.respond_to?(:id) ? tr_type.id : (tr_type.respond_to?(:to_sym) ? tr_type.to_sym : nil)
      stem=PORTRAITS[id]
      return super unless stem && $game_map && [4000,4047].include?($game_map.map_id)
      resolved=pbResolveBitmap("Graphics/Trainers/"+stem)
      raise "Kanto placeholder portrait missing: "+stem unless resolved
      resolved
    end
  end

  def self.install
    registry=GameData::TrainerType.singleton_class
    registry.prepend(Portraits) unless registry.ancestors.include?(Portraits)
  end
end
