module MapIDGalarBattlePortraitsBoot
 extend self
 PATH="Data/blue-galar-post-g5/MapIDGalarBattlePortraits.rb".freeze
 SHA="5ff94b7c50f11e9e304636c4217269f89d4480b129ea3b3b4a2401eae9916941".freeze
 def activate!
  return true if @ready
  return false if @busy
  return false unless defined?(Battle::Scene)&&defined?(MapIDGalarEncounterBridge)&&defined?(MapIDGalarFirstGym)
  @busy=true
  begin
   return false unless MapIDGalarEncounterBridge.validate_file(PATH,SHA)
   load PATH unless defined?(MapIDGalarBattlePortraits)
   return false unless MapIDGalarBattlePortraits.install!
   @ready=true
   Paldea02.note("MAPID_GALAR_BATTLE_PORTRAITS_READY nine exact local front sprites")
   true
  ensure
   @busy=false
  end
 end
 module Hook
  def note(m);r=super;MapIDGalarBattlePortraitsBoot.activate! if m.to_s.start_with?("PALDEA_FASTBOOT_FINISH","MAPID_GALAR_FIRST_GYM_READY","MAPID_GALAR_POST_G5_READY");r;end
 end
end
Paldea02.singleton_class.prepend(MapIDGalarBattlePortraitsBoot::Hook) unless Paldea02.singleton_class.ancestors.include?(MapIDGalarBattlePortraitsBoot::Hook)
MapIDGalarBattlePortraitsBoot.activate!
