module MapIDGalarMineWoobatBridgeBoot
 extend self
 PATH="Data/blue-galar-post-g5/MapIDGalarMineWoobatBridge.rb".freeze
 SHA256="c277ce28bcb794a4dfef426dbf72ba0c1ce5a72758df9599b31b4ebffa5a74df".freeze
 def activate!
  return true if @ready
  return false if @busy||@attempted
  return false unless defined?(MapIDGalarLaprasBaySpotCandidate)&&MapIDGalarLaprasBaySpotCandidate.installed?&&defined?(MapIDGalarDryVisibleBatch04Runtime)&&MapIDGalarDryVisibleBatch04Runtime.configured?
  @busy=true
  begin
   @attempted=true
   raise "Mine1 payload SHA" unless MapIDGalarEncounterBridge.validate_file(PATH,SHA256)
   load PATH
   raise "Mine1 fixed actor refused" unless MapIDGalarMineWoobatBridgeCandidate.install!
   @ready=true;Paldea02.note("MAPID_GALAR_MINE1_WOOBAT_BRIDGE_READY fixed above only; lower visual only; base350 unchanged");true
  rescue StandardError,ScriptError=>e
   Paldea02.note("MAPID_GALAR_MINE1_WOOBAT_BRIDGE_REFUSED #{e.class}: #{e.message}");false
  ensure
   @busy=false
  end
 end
 module Hook
  def note(message);r=super;MapIDGalarMineWoobatBridgeBoot.activate! if message.to_s.start_with?("MAPID_GALAR_LAPRAS_BAY_SPOT_READY");r;end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarMineWoobatBridgeBoot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarMineWoobatBridgeBoot::Hook)
MapIDGalarMineWoobatBridgeBoot.activate!
