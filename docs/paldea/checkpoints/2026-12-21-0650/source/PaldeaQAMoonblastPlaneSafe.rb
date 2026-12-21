# Isolated Moonblast rendering repair. Remove only the two confirmed stuck planes.
module PaldeaQAMoonblastPlaneSafe
  NAMES=["Move:MOONBLAST","OppMove:MOONBLAST"].freeze
  GRAPHIC="PRAS- Moonblast.png".freeze
  EXPECTED=[
    [1,0,"PRAS- Starry BG.png",0,5],
    [2,0,"",255,15],
    [0,0,"PRSFX- Moonblast1.wav",nil,5],
    [0,35,"PRSFX- Moonblast2.wav",nil,5],
    [2,45,"",0,15],
    [4,30,"",255,10],
    [3,30,"PRAS- Moonblast FG.png",0,5],
    [4,43,"",0,10]
  ].map(&:freeze).freeze

  def self.filtered(animation)
    return nil unless animation.is_a?(PBAnimation) && NAMES.include?(animation.name) &&
      animation.graphic==GRAPHIC && animation.length==60 && animation.timing.is_a?(Array) &&
      animation.timing.size==EXPECTED.size
    signature=animation.timing.map{|t|[t.timingType,t.frame,t.name,t.opacity,t.duration]}
    return nil unless signature==EXPECTED
    keep=animation.timing.select{|t|t.timingType==0}
    copy=animation.dup
    # The same original animation frames and sound remain; only plane commands are omitted.
    copy.instance_variable_set(:@timing,keep.freeze)
    copy
  end

  module Scene
    def pbAnimationCore(animation,user,target,opp=false)
      ctx=Thread.current[PaldeaQAMoveVisualCleanup::KEY]
      if ctx && ctx[:scene].equal?(self) && ctx[:move]==:MOONBLAST &&
         PaldeaQAMoveVisualCleanup.safe_map?
        filtered=PaldeaQAMoonblastPlaneSafe.filtered(animation)
        if filtered
          Paldea02.note("PALDEA_QA_MOONBLAST_PLANES_OFF samples=#{filtered.length} sounds=#{filtered.timing.size}")
          return super(filtered,user,target,opp)
        end
      end
      super
    end
  end

  def self.bind!
    return false unless BlueKalosAndroidBoot.owned? && defined?(PBAnimation) &&
      defined?(PaldeaQAMoveVisualCleanup) && Battle::Scene.method_defined?(:pbAnimationCore)
    Battle::Scene.prepend(Scene) unless Battle::Scene.ancestors.include?(Scene)
    Paldea02.note("PALDEA_QA_MOONBLAST_PLANE_SAFE_BOUND")
    true
  end
end
PaldeaQAMoonblastPlaneSafe.bind!

