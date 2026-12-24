# Clone-only diagnostic containment of the Flare Blitz scene.
# Let the complete native effect play. Never change its frames, cues or damage.
module PaldeaQAFlareBlitzCleanup
  NAME="Move:FLAREBLITZ".freeze
  GRAPHIC="PRAS- Fire.png".freeze
  TIMINGS=[
    [0,0,"PRSFX- Flare Blitz1.wav",nil,5],
    [0,14,"PRSFX- Flare Blitz2.wav",nil,5],
    [1,9,"PRAS- Outrage BG.png",0,5],
    [2,9,"",255,5],
    [2,19,"",0,5],
    [0,13,"PRSFX- Flare Blitz3.wav",nil,5],
    [0,16,"PRSFX- Flare Blitz3.wav",nil,5],
    [0,19,"PRSFX- Flare Blitz3.wav",nil,5]
  ].map(&:freeze).freeze
  def self.exact?(a)
    a.is_a?(PBAnimation) && a.name==NAME && a.graphic==GRAPHIC && a.length==28 &&
      a.timing.is_a?(Array) && a.timing.size==TIMINGS.size &&
      a.timing.map{|v|[v.timingType,v.frame,v.name,v.opacity,v.duration]}==TIMINGS
  end
  module Scene
    def pbAnimation(id,user,targets,hit=0)
      cleanup=PaldeaQAMoveVisualCleanup
      key=cleanup::KEY
      return super unless id.respond_to?(:to_sym) && id.to_sym==:FLAREBLITZ &&
        !Thread.current[key] && cleanup.safe_map?
      ctx={scene:self,move: :FLAREBLITZ,snapshots:nil,flare_probe:true}
      Thread.current[key]=ctx
      begin
        super
      ensure
        begin
          cleanup.restore_all(ctx)
        ensure
          Thread.current[key]=nil
        end
      end
    end
    def pbAnimationCore(animation,user,target,opp=false)
      key=PaldeaQAMoveVisualCleanup::KEY
      ctx=Thread.current[key]
      return super unless ctx && ctx[:flare_probe] && ctx[:scene].equal?(self)
      if PaldeaQAFlareBlitzCleanup.exact?(animation)
        Paldea02.note("PALDEA_QA_FLAREBLITZ_CLEANUP_ARMED frames=28")
        super
      else
        begin
          Thread.current[key]=nil
          super
        ensure
          Thread.current[key]=ctx
        end
      end
    end
  end
  def self.bind!
    return false unless BlueKalosAndroidBoot.owned? &&
      defined?(PaldeaQAMoveVisualCleanup) && defined?(PBAnimation) &&
      Battle::Scene.method_defined?(:pbAnimation) && Battle::Scene.method_defined?(:pbAnimationCore)
    Battle::Scene.prepend(Scene) unless Battle::Scene.ancestors.include?(Scene)
    true
  end
end
PaldeaQAFlareBlitzCleanup.bind!
