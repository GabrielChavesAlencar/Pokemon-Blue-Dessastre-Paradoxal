# Production candidate: exact source-run payloads, three independent ground channels.
module MapIDGalarGround38Boot
 extend self
 PAYLOAD={"Data/blue-galar-post-g5/Ground38SourceData.rb"=>"7d0ffc09867fcf8f0683a995e2a23059c9438169ab1165c476d9ea3e2852a22d","Data/blue-galar-post-g5/MapIDGalarGround38Runtime.rb"=>"f35c96c80caa2d8449c46f4dd64f2d8440a900a3217ed32b4339aa17d8ebf977"}.freeze
 def ready?;@ready==true;end
 def activate!
  return true if ready?
  return false if @busy||@attempted
  return false unless defined?(MapIDGalarGround20Boot)&&MapIDGalarGround20Boot.ready?&&defined?(MapIDGalarGround20Runtime)&&MapIDGalarGround20Runtime.ready?&&defined?(MapIDGalarDexProjection)
  @busy=true
  begin
   @attempted=true
   raise "ground38 exact payload pins" unless PAYLOAD.all?{|p,h|MapIDGalarEncounterBridge.validate_file(p,h)}
   raise "ground38 registry collision" if defined?(MapIDGalarGround38Runtime)||defined?(MapIDGalarGround38SourceData)
   PAYLOAD.each_key{|p|load p}
   raise "ground38 production binding refused" unless MapIDGalarGround38Runtime.install!&&MapIDGalarGround38Runtime.ready?
   MapIDGalarDexProjection.singleton_class.prepend(DexHook) unless MapIDGalarDexProjection.singleton_class.ancestors.include?(DexHook)
   @ready=true;Paldea02.note("MAPID_GALAR_GROUND38_READY 38 exact ground source tables; three independent channels, two Cap owners");true
  rescue StandardError,ScriptError=>e
   Paldea02.note("MAPID_GALAR_GROUND38_REFUSED #{e.class}: #{e.message}");false
  ensure;@busy=false;end
 end
 module DexHook
  def all_rows
   out=super
   return out unless MapIDGalarGround38Boot.ready?&&MapIDGalarGround38Runtime.ready?
   MapIDGalarGround38SourceData::GROUPS.each_value do |g|
    g["source_tables"].each{|r|table_rows(out,g["map_id"],r["id"],nil,r["conditions"])}
   end
   out
  end
 end
 module Hook
  def note(m);r=super;MapIDGalarGround38Boot.activate! if m.to_s.start_with?("MAPID_GALAR_GROUND20_READY","PALDEA_FASTBOOT_FINISH");r;end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarGround38Boot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarGround38Boot::Hook)
MapIDGalarGround38Boot.activate!
