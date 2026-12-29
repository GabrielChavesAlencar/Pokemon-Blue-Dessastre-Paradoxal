# Exact proven East Lake movement-only release; no encounter tables or island.
module MapIDGalarEastLakePureWaterBoot
 extend self
 PATH="Data/blue-galar-post-g5/MapIDGalarEastLakePureWater.rb".freeze
 SHA256="c2fb598db23bc580f5d74be290128a32cbd2d32f6782c61215fb6abb69ec2868".freeze
 def ready?;@ready==true;end
 def activate!
  return true if ready?
  return false if @busy||@attempted
  return false unless defined?(MapIDGalarG6Native)&&MapIDGalarG6Native.ready?&&defined?(MapIDGalarFirstGym)&&MapIDGalarFirstGym.ready?&&defined?(MapIDGalarWildAreaClimateRuntime)&&MapIDGalarWildAreaClimateRuntime.configured?&&MapIDGalarWildAreaClimateRuntime.count_new_tables==160
  @busy=true
  begin
   @attempted=true
   crypto=BlueMapIDKalosStartSeal.crypto
   raise "East Lake source mismatch" unless crypto&&File.file?(PATH)&&!File.symlink?(PATH)&&crypto.sha256(File.binread(PATH))==SHA256
   raise "East Lake runtime collision" if defined?(MapIDGalarEastLakePureWater)
   load PATH
   raise "East Lake native mask binding failed" unless MapIDGalarEastLakePureWater.bind!&&MapIDGalarEastLakePureWater.ready?&&MapIDGalarEastLakePureWater::CELLS.size==763
   @ready=true
   Paldea02.note("MAPID_GALAR_EASTLAKE_7042_WATER_READY 763 exact water cells; legacy encounters held; island held")
   true
  rescue StandardError,ScriptError=>e
   MapIDGalarEastLakePureWater.unbind! if defined?(MapIDGalarEastLakePureWater)&&MapIDGalarEastLakePureWater.respond_to?(:unbind!)
   Paldea02.note("MAPID_GALAR_EASTLAKE_7042_WATER_REFUSED #{e.class}: #{e.message}");false
  ensure
   @busy=false
  end
 end
 module Hook
  def note(m)
   r=super
   MapIDGalarEastLakePureWaterBoot.activate! if m.to_s.start_with?("MAPID_GALAR_WILD_BATCH03_READY","MAPID_GALAR_POST_G5_READY")
   r
  end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarEastLakePureWaterBoot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarEastLakePureWaterBoot::Hook)
MapIDGalarEastLakePureWaterBoot.activate!
