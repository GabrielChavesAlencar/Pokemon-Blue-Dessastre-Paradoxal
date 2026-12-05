module PaldeaA04ReciprocalNative
end
require_relative "paldea_a03l_player_home_native"
require_relative "paldea_a03n_physical_prologue"
require_relative "paldea_a03p_first_mom_native_boot"
require_relative "paldea_a03q_clavell_native_boot"
require_relative "paldea_a03r_equipment_native_boot"
ENV.update("GITHUB_REPOSITORY"=>"GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
           "GITHUB_ACTIONS"=>"true","RUNNER_ENVIRONMENT"=>"github-hosted",
           "GITHUB_REF"=>"refs/heads/qa/mapid-paldea-a03r-equipment-desk-source",
           "BLUE_PALDEA_A03R_EQUIPMENT"=>"1")
root=PaldeaA03lHomeNative
intro=PaldeaA03nPhysicalIntro
raise "third page missing in valid fixture" unless root.intro_ids==[451,452,453]
ENV["BLUE_PALDEA_A03Q_CLAVELL"]="1"
raise "overlapping fixtures admitted" unless root.intro_ids.empty?
ENV["BLUE_PALDEA_A03Q_CLAVELL"]="0"
ENV["GITHUB_REF"]="refs/heads/qa/mapid-paldea-a03q-clavell-source"
raise "desk admitted off exact branch" unless root.intro_ids.empty?
order=intro::Order.new
raise "premature desk admitted" if order.accept(453,[8027,9,6,8]) { raise "unearned" }
raise "Mom missing" unless order.accept(451,[8027,22,9,8]) { }
raise "premature desk admitted after Mom" if order.accept(453,[8027,9,6,8]) { raise "unearned" }
raise "Clavell missing" unless order.accept(452,[8027,22,17,8]) { }
raise "desk wrong pose passed" if order.accept(453,[8027,9,6,2]) { raise "wrong pose" }
raise "desk missing" unless order.accept(453,[8027,9,6,8]) { }
raise "desk replayed" if order.accept(453,[8027,9,6,8]) { raise "replayed" }
gate=PaldeaA03pFirstMomBoot::DialogueGate.new(453)
begin
  gate.watch(Object.new,intro::LINES.fetch(452),true,nil) { raise "wrong line entered" }
  raise "the Clavell line was admitted at the desk"
rescue RuntimeError => e
  raise unless e.message=="not the exact one-line Mom dialogue"
end
puts "MAPID_PALDEA_A03R_DESK_THIRD_ONLY_EXACT_SCOPE_OK"
