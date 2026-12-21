# Isolated Thunderbolt rendering repair. Remove only the confirmed foreground flash.
module PaldeaQAThunderboltPlaneSafe
  NAMES=["Move:THUNDERBOLT"].freeze
  GRAPHIC="PRAS- Electric.png".freeze
  EXPECTED=[
    [1,0,"PRAS- Black BG.png",0,5],
    [2,0,"",255,5],
    [0,14,"PRSFX- Thunderbolt1.wav",nil,5],
    [0,1,"PRSFX- Thunderbolt2.wav",nil,5],
    [2,23,"",0,3],
    [3,12,"PRAS- Flash FG.png",120,5],
    [4,13,"",0,1]
  ].map(&:freeze).freeze

  def self.filtered(animation)
    return nil unless animation.is_a?(PBAnimation) && NAMES.include?(animation.name) &&
      animation.graphic==GRAPHIC && animation.length==27 && animation.timing.is_a?(Array) &&
      animation.timing.size==EXPECTED.size
    signature=animation.timing.map{|t|[t.timingType,t.frame,t.name,t.opacity,t.duration]}
    return nil unless signature==EXPECTED
    keep=animation.timing.first(5)
    copy=animation.dup
    # The same original animation frames and sound remain; only the two foreground flash commands are omitted.
    copy.instance_variable_set(:@timing,keep.freeze)
    copy
  end

  module Scene
    def pbAnimationCore(animation,user,target,opp=false)
      ctx=Thread.current[PaldeaQAMoveVisualCleanup::KEY]
      if ctx && ctx[:scene].equal?(self) && ctx[:move]==:THUNDERBOLT &&
         PaldeaQAMoveVisualCleanup.safe_map?
        filtered=PaldeaQAThunderboltPlaneSafe.filtered(animation)
        if filtered
          Paldea02.note("PALDEA_QA_THUNDERBOLT_PLANES_OFF samples=#{filtered.length} sounds=#{filtered.timing.count{|t|t.timingType==0}}")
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
    Paldea02.note("PALDEA_QA_THUNDERBOLT_PLANE_SAFE_BOUND")
    true
  end
end
PaldeaQAThunderboltPlaneSafe.bind!

