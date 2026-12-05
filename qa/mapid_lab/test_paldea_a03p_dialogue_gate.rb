module PaldeaA03lHomeNative
end
require_relative "paldea_a03n_physical_prologue"
require_relative "paldea_a03p_first_mom_native_boot"
Gate=PaldeaA03pFirstMomBoot::DialogueGate
Callsite=Struct.new(:base_label,:lineno)
W=Struct.new(:busy,:waitcount) do
  def busy?; busy; end
end
gate=Gate.new
window=W.new(true,0)
good=Callsite.new("pbMessageDisplay",641)
bad=Callsite.new("pbShowCommands",641)
raise "used input outside renderer" if gate.dismiss?(10,10,good)
gate.watch(window,PaldeaA03nPhysicalIntro::LINES.fetch(451),true,nil) do
  raise "skipped text typing" if gate.dismiss?(10,10,good)
  window.busy=false
  window.waitcount=1
  raise "ignored dialog wait" if gate.dismiss?(10,10,good)
  window.waitcount=0
  raise "used input in unrelated window" if gate.dismiss?(10,10,bad)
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
