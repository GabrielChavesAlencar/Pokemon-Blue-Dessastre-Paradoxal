# Visual2x-scoped native timing capture recovery; original animation remains owner.
module MapIDDynamaxAnimationTimingSafety
  ACTIVE_KEY=:mapid_dynamax_visual_timing_battle
  SEEN=:@mapid_dynamax_visual_timing_seen
  def self.needed?(timings,kind,frame,old)
    return false unless old.is_a?(Array) && (0...4).all?{|i|old[i].nil?}
    timings.any?{|i|i.timingType==kind && i.duration && i.duration>0 && i.frame<frame && i.frame+i.duration>=frame}
  end
  def self.capture_missing!(timings,kind,frame,graphic,color,old)
    return false unless needed?(timings,kind,frame,old)
    # Exact original PBAnimation timingType2/4 start-frame snapshot semantics.
    layer=graphic.bitmap.nil? ? color : graphic
    old[0]=graphic.bitmap.nil? ? 0 : (graphic.ox || 0)
    old[1]=graphic.bitmap.nil? ? 0 : (graphic.oy || 0)
    old[2]=layer.opacity || 0
    old[3]=layer.color.clone || Color.new(0,0,0,0)
    true
  end
  module RecognizeActualMax
    def mapid_dmax_visual_sync!
      ret=super
      if mapid_dmax_visual_active? && @battler && @battler.respond_to?(:battle)
        b=@battler.battle
        b.instance_variable_set(MapIDDynamaxAnimationTimingSafety::SEEN,true) if b && !b.instance_variable_get(MapIDDynamaxAnimationTimingSafety::SEEN)
      end
      ret
    end
  end
  module SceneScope
    def pbAnimationCore(*a,&b)
      prev=Thread.current[MapIDDynamaxAnimationTimingSafety::ACTIVE_KEY]
      current=@battle
      Thread.current[MapIDDynamaxAnimationTimingSafety::ACTIVE_KEY]=current && current.instance_variable_get(MapIDDynamaxAnimationTimingSafety::SEEN) ? current : nil
      begin
        super
      ensure
        Thread.current[MapIDDynamaxAnimationTimingSafety::ACTIVE_KEY]=prev
      end
    end
    def pbEndBattle(*a,&b)
      current=@battle
      super
    ensure
      current.remove_instance_variable(MapIDDynamaxAnimationTimingSafety::SEEN) if current && current.instance_variable_defined?(MapIDDynamaxAnimationTimingSafety::SEEN)
    end
  end
  module NativeTiming
    def playTiming(frame,bgGraphic,bgColor,foGraphic,foColor,oldbg=[],oldfo=[],user=nil)
      b=Thread.current[MapIDDynamaxAnimationTimingSafety::ACTIVE_KEY]
      if b && b.instance_variable_get(MapIDDynamaxAnimationTimingSafety::SEEN)
        r1=MapIDDynamaxAnimationTimingSafety.capture_missing!(@timing,2,frame,bgGraphic,bgColor,oldbg)
        r2=MapIDDynamaxAnimationTimingSafety.capture_missing!(@timing,4,frame,foGraphic,foColor,oldfo)
        Paldea02.note("MAPID_DYNAMAX_TIMING_CAPTURE_RECOVERED frame=#{frame} bg=#{r1} fo=#{r2}") if r1 || r2
      end
      super
    end
  end
  def self.ready?;@installed==true;end
  def self.install!
    return true if ready?
    return false unless MapIDDynamaxBattleVisual.ready? && defined?(PBAnimation) && PBAnimation.method_defined?(:playTiming) && Battle::Battler.method_defined?(:battle)
    Battle::Scene::BattlerSprite.prepend(RecognizeActualMax)
    Battle::Scene.prepend(SceneScope)
    PBAnimation.prepend(NativeTiming)
    @installed=true
    Paldea02.note("MAPID_DYNAMAX_TIMING_SAFETY_READY exact missing start capture only")
    true
  end
end
