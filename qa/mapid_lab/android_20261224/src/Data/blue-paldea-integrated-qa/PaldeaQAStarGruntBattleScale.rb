# Clone-only: preserve original Paldea grunt artwork, scale its native battle bitmap at integer 2x.
module PaldeaQAStarGruntBattleScale
  SCALE=2
  SOURCE_SIDE=80
  OUTPUT_SIDE=SOURCE_SIDE*SCALE
  PINS={
    "Data/QA02Scripts.rxdata"=>["5fa62c6b33719c949201483dfda3ca7f55baa34cd6866213f2466b4d518bfb80",24_000_000].freeze,
    "Data/blue-paldea-integrated-qa/PaldeaQAStarGruntPortraits.rb"=>["2c18b1f77d2890ebca100541789b87ce8b4d2bbca86a6abf292606901f548611",150_000].freeze
  }.freeze

  # IconSprite owns this adapter, just like it owns its AnimatedBitmap.
  class SizedIcon
    attr_reader :bitmap
    def initialize(bitmap); @bitmap=bitmap; end
    def width; @bitmap.width; end
    def height; @bitmap.height; end
    def length; 1; end
    def totalFrames; 1; end
    def currentIndex; 0; end
    def [](index); index==0 ? @bitmap : nil; end
    def update; end
    def disposed?; @bitmap.disposed?; end
    def dispose; @bitmap.dispose unless disposed?; end
  end

  def self.copy_nearest(bmp)
    scaled=Bitmap.new(OUTPUT_SIDE,OUTPUT_SIDE)
    begin
      SOURCE_SIDE.times do |y|
        SOURCE_SIDE.times do |x|
          color=bmp.get_pixel(x,y)
          next if color.alpha<=0
          scaled.fill_rect(x*SCALE,y*SCALE,SCALE,SCALE,color)
        end
      end
      return scaled
    rescue StandardError
      scaled.dispose unless scaled.disposed?
      raise
    end
  end

  def self.upscale(sprite,path)
    return false unless sprite.is_a?(IconSprite) && !sprite.disposed? && sprite.name==path
    old=sprite.instance_variable_get(:@_iconbitmap)
    source=sprite.bitmap
    return false if old.is_a?(SizedIcon) || !old || !source || source.disposed?
    return false unless old.bitmap.equal?(source) && old.length==1 &&
      [source.width,source.height]==[SOURCE_SIDE,SOURCE_SIDE]
    r=sprite.src_rect
    original=[r.x,r.y,r.width,r.height,sprite.ox,sprite.oy]
    # This asset is a still portrait, so do not replace animated filmstrips.
    return false unless original.first(4)==[0,0,SOURCE_SIDE,SOURCE_SIDE]
    result=copy_nearest(source)
    replacement=SizedIcon.new(result)
    begin
      sprite.bitmap=result
      sprite.src_rect.set(0,0,OUTPUT_SIDE,OUTPUT_SIDE)
      sprite.ox=OUTPUT_SIDE/2
      sprite.oy=OUTPUT_SIDE
      sprite.instance_variable_set(:@_iconbitmap,replacement)
    rescue StandardError
      sprite.instance_variable_set(:@_iconbitmap,old)
      sprite.bitmap=source
      sprite.src_rect.set(*original.first(4))
      sprite.ox,sprite.oy=original[4],original[5]
      replacement.dispose
      raise
    end
    old.dispose
    true
  end

  module FrontBattlePortrait
    def pbCreateTrainerFrontSprite(idx,trainer_type,count=1)
      result=super
      begin
        portraits=PaldeaQAStarGruntPortraits
        ctx,sex=Thread.current[PaldeaQAStarGruntPortraits::ACTIVE]
        return result unless trainer_type==:PALDEA_STARFALL_QA && PaldeaQAStarGruntPortraits::ART.key?(sex) &&
          PaldeaStarfallBattles.native_active? && portraits.ctx_ok?(ctx)
        sprite=@sprites && @sprites["trainer_#{idx+1}"]
        if PaldeaQAStarGruntBattleScale.upscale(sprite,PaldeaQAStarGruntPortraits::ART.fetch(sex))
          Paldea02.note("PALDEA_QA_STAR_GRUNT_SCALE #{ctx[:role]} #{ctx[:crew]} #{sex} 80x80->160x160")
        end
      rescue StandardError=>e
        # A resize error never swallows an engine error or disrupts the battle.
        Paldea02.fail_at("PALDEA_QA_STAR_GRUNT_SCALE_FAIL",e)
      end
      result
    end
  end

  def self.bind!
    return false unless BlueKalosAndroidBoot.owned?
    return false unless defined?(PaldeaQAStarGruntPortraits) &&
      Battle::Scene.method_defined?(:pbCreateTrainerFrontSprite)
    c=BlueMapIDKalosStartSeal.crypto
    PINS.each do |path,(hash,limit)|
      PaldeaAndroidDisposableProfile.verify!(path,hash,c,limit)
    end
    sc=Battle::Scene
    sc.prepend(FrontBattlePortrait) unless sc.ancestors.include?(FrontBattlePortrait)
    Paldea02.note("PALDEA_QA_STAR_GRUNT_SCALE_BOUND 2x")
    true
  end
end
PaldeaQAStarGruntBattleScale.bind!
