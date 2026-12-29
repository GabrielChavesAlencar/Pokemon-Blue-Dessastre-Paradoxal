module MapIDGalarClassBattlePortraitsBoot
 extend self
 PATH="Data/blue-galar-post-g5/MapIDGalarClassBattlePortraits.rb".freeze
 SHA="01307986b3b7bac479734261db76916052e11c74ddec32d5e317ca5d2daf4131".freeze
 def activate!
  return true if @ready
  return false if @busy
  return false unless defined?(MapIDGalarBattlePortraits)&&MapIDGalarBattlePortraits.ready?&&defined?(MapIDGalarG6Native)&&defined?(MapIDGalarSixthEighthGyms::NativeHost)&&defined?(MapIDGalarEncounterBridge)
  @busy=true
  begin
   return false unless MapIDGalarEncounterBridge.validate_file(PATH,SHA)
   load PATH unless defined?(MapIDGalarClassBattlePortraits)
   return false unless MapIDGalarClassBattlePortraits.install!
   @ready=true
   Paldea02.note("MAPID_GALAR_CLASS_BATTLE_PORTRAITS_READY 10 local class portraits; 23 exact authored trainers")
   true
  ensure
   @busy=false
  end
 end
 module Hook
  def note(m);r=super;MapIDGalarClassBattlePortraitsBoot.activate! if m.to_s.start_with?("PALDEA_FASTBOOT_FINISH","MAPID_GALAR_POST_G5_READY","MAPID_GALAR_BATTLE_PORTRAITS_READY");r;end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarClassBattlePortraitsBoot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarClassBattlePortraitsBoot::Hook)
MapIDGalarClassBattlePortraitsBoot.activate!
