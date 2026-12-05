module PaldeaA03lHomeNative
end
require_relative "paldea_a03n_physical_prologue"
require_relative "paldea_a03p_first_mom_native_boot"
Gate=PaldeaA03pFirstMomBoot::DialogueGate
Callsite=Struct.new(:path,:base_label,:lineno)
MethodSite=Struct.new(:owner,:source_location,:super_method)
class Game_Player; end
W=Struct.new(:busy,:waitcount) do
  def busy?; busy; end
end
gate=Gate.new
window=W.new(true,0)
good=Callsite.new("Section088","pbMessageDisplay",641)
bad=Callsite.new("Section088","pbShowCommands",641)
decoy=Callsite.new("another script","pbMessageDisplay",641)
proof=PaldeaA03pFirstMomBoot
correct_message=MethodSite.new(Object,["Section088",405],nil)
correct_action=MethodSite.new(Game_Player,["[v21.1 Hotfixes] Misc bug fixes.rb",636],nil)
proof.assert_native_entries(correct_message,correct_action)
[
  [correct_message,MethodSite.new(Game_Player,["Section046",353],nil),"unexpected action owner/site"],
  [correct_message,MethodSite.new(Game_Player,["[v21.1 Hotfixes] Misc bug fixes.rb",267],nil),"unexpected action owner/site"],
  [correct_message,MethodSite.new(Game_Player,["[v21.1 Hotfixes] Misc bug fixes.rb",636],correct_action),"unexpected action owner/site"],
  [MethodSite.new(Object,["another script",405],nil),correct_action,"unexpected message owner/site"],
  [MethodSite.new(Module,["Section088",405],nil),correct_action,"unexpected message owner/site"]
].each do |message,action,reason|
  begin
    proof.assert_native_entries(message,action)
    raise "unverified method was allowed"
  rescue RuntimeError => e
    raise unless e.message.start_with?("A03p first Mom: #{reason}:")
  end
end
raise "used input outside renderer" if gate.dismiss?(10,10,good)
gate.watch(window,PaldeaA03nPhysicalIntro::LINES.fetch(451),true,nil) do
  raise "skipped text typing" if gate.dismiss?(10,10,good)
  window.busy=false
  window.waitcount=1
  raise "ignored dialog wait" if gate.dismiss?(10,10,good)
  window.waitcount=0
  raise "used input in unrelated window" if gate.dismiss?(10,10,bad)
  raise "accepted forged same-name caller" if gate.dismiss?(10,10,decoy)
  raise "Back or arbitrary key allowed" if gate.dismiss?(9,10,good)
  raise "one native close not authorized" unless gate.dismiss?(10,10,good)
  raise "second close allowed" if gate.dismiss?(10,10,good)
end
raise "unverified counts" unless [gate.shown,gate.used]==[1,1]
begin
  gate.watch(window,PaldeaA03nPhysicalIntro::LINES.fetch(451),true,nil) { raise "reentered" }
  raise "duplicate message admitted"
rescue RuntimeError => e
  raise unless e.message=="not the exact one-line Mom dialogue"
end
raise "window scope leaked" if gate.dismiss?(10,10,good)
puts "MAPID_PALDEA_A03P_DIALOGUE_CLOSE_ONLY_PREFLIGHT_OK"
