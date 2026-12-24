# QA-only presentation: keep signed Starmobile names inside the native name lane.
module PaldeaQAStarmobileNameFit
  NAME_WIDTH=116
  MIN_SIZE=10
  module Draw
    def draw_name
      b=@battler
      img=self.bitmap
      return super unless b && b.index.odd? && b.pokemon && img && !img.disposed?
      return super unless BlueKalosAndroidBoot.owned? &&
        Thread.current[PaldeaQAStarmobileBoss::ACTIVE] &&
        PaldeaQAStarmobileLastAndHUD.signed(b.pokemon)
      label=b.name
      return super unless label.is_a?(String) && !label.empty? &&
        @spriteBaseX.is_a?(Numeric) && img.text_size(label).width>NAME_WIDTH
      f=img.font
      original=f.size
      return super unless original.is_a?(Integer) && original>MIN_SIZE
      begin
        size=original
        while size>MIN_SIZE && img.text_size(label).width>NAME_WIDTH
          size-=1
          f.size=size
        end
        if img.text_size(label).width>NAME_WIDTH
          f.size=original
          return super
        end
        box=Battle::Scene::PokemonDataBox
        # Keep the actual full name and use the native anchors and colors.
        pbDrawTextPositions(img,[[label,@spriteBaseX+8,12,:left,
          box::NAME_BASE_COLOR,box::NAME_SHADOW_COLOR]])
      ensure
        f.size=original
      end
    end
  end
  def self.bind!
    return false unless BlueKalosAndroidBoot.owned?
    return false unless defined?(PaldeaQAStarmobileLastAndHUD)
    box=Battle::Scene::PokemonDataBox
    return false unless box.method_defined?(:draw_name)
    box.prepend(Draw) unless box.ancestors.include?(Draw)
    true
  end
end
PaldeaQAStarmobileNameFit.bind!

