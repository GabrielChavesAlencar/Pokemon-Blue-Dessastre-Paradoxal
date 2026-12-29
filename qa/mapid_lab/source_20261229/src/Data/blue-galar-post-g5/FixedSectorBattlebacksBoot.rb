module MapIDGalarFixedSectorBattlebacksBoot
 extend self
 PATH="Data/blue-galar-post-g5/MapIDGalarFixedSectorBattlebacks.rb".freeze
 SHA256="c11f64b0e3a70d2e127a491fee6f7d185f7d90c0097e9db846d5a131177a8c41".freeze
 def activate!
  return true if @ready
  return false if @busy||@attempted
  return false unless defined?(MapIDGalarFixedRouteVisibleRuntime)&&MapIDGalarFixedRouteVisibleRuntime.configured?&&defined?(MapIDAllRegionalBattlebacks)&&MapIDAllRegionalBattlebacks.ready?
  @busy=true
  begin
   @attempted=true
   raise "fixed sector backdrop payload SHA" unless MapIDGalarEncounterBridge.validate_file(PATH,SHA256)
   load PATH
   raise "fixed sector backdrop install refused" unless MapIDGalarFixedSectorBattlebacks.install!
   @ready=true;Paldea02.note("MAPID_GALAR_FIXED_SECTOR_BATTLEBACKS_READY native assets; signed R6/R8/R9 dry sector only");true
  rescue StandardError,ScriptError=>e
   Paldea02.note("MAPID_GALAR_FIXED_SECTOR_BATTLEBACKS_REFUSED #{e.class}: #{e.message}");false
  ensure
   @busy=false
  end
 end
 module Hook
  def note(m);r=super;MapIDGalarFixedSectorBattlebacksBoot.activate! if m.to_s.start_with?("MAPID_GALAR_FIXED_VISIBLE_READY")||m.to_s.start_with?("MAPID_REGIONAL_BATTLEBACKS_READY");r;end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarFixedSectorBattlebacksBoot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarFixedSectorBattlebacksBoot::Hook)
MapIDGalarFixedSectorBattlebacksBoot.activate!
