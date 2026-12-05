# Artwork only: no persistent trainer identity or catalog edits.
module BlueUnovaOriginalPlaceholders
  PORTRAITS={
    :UNOVAIAN_B1W1_BIANCA=>"BlueUnovaQA_Bianca",
    :UNOVAIAN_B1W1_CHEREN=>"BlueUnovaQA_Cheren",
    :KANTOIAN_FRLG_RUIN_MANIAC=>"BlueUnovaQA_N"
  }.freeze
  OWNED_MAPS={
    :UNOVAIAN_B1W1_BIANCA=>[4000,4047].freeze,
    :UNOVAIAN_B1W1_CHEREN=>[4000].freeze,
    :KANTOIAN_FRLG_RUIN_MANIAC=>[4005].freeze
  }.freeze
  SHEETS=%w[Bianca Cheren Juniper Mom Father N Ghetsis].freeze

  module Portraits
    def front_sprite_filename(tr_type)
      id=tr_type.respond_to?(:id) ? tr_type.id : (tr_type.respond_to?(:to_sym) ? tr_type.to_sym : nil)
      return super unless $game_map && OWNED_MAPS.fetch(id,[]).include?($game_map.map_id)
      stem=PORTRAITS.fetch(id)
      resolved=pbResolveBitmap("Graphics/Trainers/"+stem)
      raise "Missing original Unova portrait "+stem unless resolved
      resolved
    end
  end

  def self.install
    registry=GameData::TrainerType.singleton_class
    registry.prepend(Portraits) unless registry.ancestors.include?(Portraits)
  end

  def self.native_bitmap_checks
    paths=SHEETS.map { |r| ["Graphics/Characters/BlueUnovaQA_"+r,256] }
    paths+=PORTRAITS.values.map { |name| ["Graphics/Trainers/"+name,160] }
    paths.each do |base,size|
      bitmap=Bitmap.new(base+".png")
      begin
        raise "Original Unova PNG dimensions changed: "+base unless bitmap.width==size && bitmap.height==size
        raise "Original Unova PNG is not transparent: "+base unless bitmap.get_pixel(0,0).alpha==0
      ensure
        bitmap.dispose
      end
    end
  end
end
