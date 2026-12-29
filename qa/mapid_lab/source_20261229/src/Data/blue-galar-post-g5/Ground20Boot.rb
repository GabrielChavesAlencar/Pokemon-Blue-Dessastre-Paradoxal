# Production candidate: two exact already tested payloads, dedicated ground channel.
module MapIDGalarGround20Boot
 extend self
 PAYLOAD={"Data/blue-galar-post-g5/Ground20SourceData.rb"=>"2ba758db35a869554c7984c54412bfd86d067831aeae789ad978687045375438","Data/blue-galar-post-g5/MapIDGalarGround20Runtime.rb"=>"ad15f3f46857e9c855e1524a9da9dd0de00e5b4dd3a405095476d60a90ec479b"}.freeze
 def ready?;@ready==true;end
 def activate!
  return true if ready?
  return false if @busy||@attempted
  return false unless defined?(MapIDGalarLakeOutrageLandBoot)&&MapIDGalarLakeOutrageLandBoot.ready?&&defined?(MapIDGalarClassBattlePortraits)&&MapIDGalarClassBattlePortraits.ready?&&defined?(MapIDGalarEncounterBridge)&&defined?(MapIDGalarDexProjection)
  @busy=true
  begin
   @attempted=true
   raise "ground20 exact payload pins" unless PAYLOAD.all?{|p,h|MapIDGalarEncounterBridge.validate_file(p,h)}
   raise "ground20 registry collision" if defined?(MapIDGalarGround20Runtime)||defined?(MapIDGalarGround20SourceData)
   PAYLOAD.each_key{|p|load p}
   raise "ground20 production binding refused" unless MapIDGalarGround20Runtime.install!&&MapIDGalarGround20Runtime.ready?
   MapIDGalarDexProjection.singleton_class.prepend(DexHook) unless MapIDGalarDexProjection.singleton_class.ancestors.include?(DexHook)
   @ready=true;Paldea02.note("MAPID_GALAR_GROUND20_READY 20 exact ground source tables; separate moving actor and Dex projection");true
  rescue StandardError,ScriptError=>e
   Paldea02.note("MAPID_GALAR_GROUND20_REFUSED #{e.class}: #{e.message}");false
  ensure;@busy=false;end
 end
 module DexHook
  def all_rows
   out=super
   return out unless MapIDGalarGround20Boot.ready?&&MapIDGalarGround20Runtime.ready?
   MapIDGalarGround20SourceData::GROUPS.each_value do |g|
    g["source_tables"].each{|r|table_rows(out,g["map_id"],r["id"],nil,r["conditions"])}
   end
   out
  end
 end
 module Hook
  def note(m);r=super;MapIDGalarGround20Boot.activate! if m.to_s.start_with?("MAPID_GALAR_LAKE_OUTRAGE_LAND_READY","MAPID_GALAR_CLASS_BATTLE_PORTRAITS_READY","PALDEA_FASTBOOT_FINISH");r;end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarGround20Boot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarGround20Boot::Hook)
MapIDGalarGround20Boot.activate!
