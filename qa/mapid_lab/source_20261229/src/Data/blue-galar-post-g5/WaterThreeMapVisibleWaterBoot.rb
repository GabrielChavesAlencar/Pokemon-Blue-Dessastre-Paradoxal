# Verified ordinary visible-water source release only; separate native Water Bike movement and fishing.
module MapIDGalarVerifiedVisibleWaterBoot
 extend self
 PAYLOAD={"Data/blue-galar-post-g5/WaterThreeMapVerifiedNativeReceipts.rb"=>"b6cee0c703ba7ab48266f376c666dec0d8e9cf6248cfac567f7933fe0e0aff94","Data/blue-galar-post-g5/WaterSixMapNativeSourceData.rb"=>"8b3af61519bc2ba19ec9fc38d38ca550ddef987ae5b23e7b361a19e7dca37868","Data/blue-galar-post-g5/MapIDGalarVerifiedVisibleWaterRuntime.rb"=>"00c6a50aa22376a9281a3eecc8739cc8189ba2f7eb8b314751383c4749cfd79e"}.freeze
 SELECTED=[7043,7045,7047].freeze
 def ready?;@ready==true;end
 def activate!
  return true if ready?
  return false if @busy||@attempted
  return false unless defined?(MapIDGalarEastLakeVisibleWaterBoot)&&MapIDGalarEastLakeVisibleWaterBoot.ready?&&defined?(MapIDGalarWildAreaClimateRuntime)&&MapIDGalarWildAreaClimateRuntime.count_new_tables>=358&&defined?(MapIDGalarEncounterBridge)&&MapIDGalarEncounterBridge.approved_count==350&&SELECTED.all?{|id|MapIDGalarWildAreaClimateRuntime.active_daily_maps.include?(id)}
  @busy=true
  begin
   @attempted=true
   raise "Three-map water exact payload pins" unless PAYLOAD.all?{|p,h|MapIDGalarEncounterBridge.validate_file(p,h)}
   raise "Three-map water registry collision" if defined?(MapIDGalarVerifiedVisibleWaterRuntime)||defined?(MapIDGalarWaterSixMapNativeSourceData)||defined?(MapIDGalarWaterThreeMapVerifiedNativeReceipts)
   PAYLOAD.each_key{|p|load p}
   raise "Three-map water native verified binding refused" unless MapIDGalarVerifiedVisibleWaterRuntime.configure_production!(MapIDGalarWaterSixMapNativeSourceData::DATA,SELECTED,MapIDGalarWaterThreeMapVerifiedNativeReceipts::APPROVED)&&MapIDGalarVerifiedVisibleWaterRuntime.configured?
   @ready=true
   Paldea02.note("MAPID_GALAR_THREE_MAP_VISIBLE_WATER_READY 54 source tables; 9 independently verified water components; 7048/7049/7054 held")
   true
  rescue StandardError,ScriptError=>e
   Paldea02.note("MAPID_GALAR_THREE_MAP_VISIBLE_WATER_REFUSED #{e.class}: #{e.message}");false
  ensure
   @busy=false
  end
 end
 module Hook
  def note(m)
   r=super
   MapIDGalarVerifiedVisibleWaterBoot.activate! if m.to_s.start_with?("MAPID_GALAR_EASTLAKE_7042_VISIBLE_WATER_READY","MAPID_GALAR_POST_G5_READY","MAPID_GALAR_WILD_BATCH06_READY","PALDEA_FASTBOOT_FINISH")
   r
  end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarVerifiedVisibleWaterBoot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarVerifiedVisibleWaterBoot::Hook)
MapIDGalarVerifiedVisibleWaterBoot.activate!
