module PaldeaA04ReciprocalNative
end
require_relative "paldea_a03l_player_home_native"
require_relative "paldea_a03n_physical_prologue"
require_relative "paldea_a03p_first_mom_native_boot"
require_relative "paldea_a03q_clavell_native_boot"
root=PaldeaA03lHomeNative
intro=PaldeaA03nPhysicalIntro
ENV.update("GITHUB_REPOSITORY"=>"GabrielChavesAlencar/Pokemon-Blue-Dessastre-Paradoxal",
           "GITHUB_ACTIONS"=>"true","RUNNER_ENVIRONMENT"=>"github-hosted")
p_branch="refs/heads/qa/mapid-paldea-a03p-first-mom-native-draft"
q_branch="refs/heads/qa/mapid-paldea-a03q-clavell-source"
def with(mode_p,mode_q,ref)
  ENV.update("BLUE_PALDEA_A03P_FIRST_MOM"=>mode_p,"BLUE_PALDEA_A03Q_CLAVELL"=>mode_q,"GITHUB_REF"=>ref)
end
with("1","0",p_branch)
raise "more than Mom in prior fixture" unless root.intro_ids==[451]
with("1","0",q_branch)
raise "Mom fixture leaks into next branch" unless root.intro_ids.empty?
with("0","1",q_branch)
raise "wrong A03q pages" unless root.intro_ids==[451,452]
with("1","1",q_branch)
raise "overlapping modes admitted" unless root.intro_ids.empty?
with("0","1",q_branch)
ENV["RUNNER_ENVIRONMENT"]="self-hosted"
raise "other runner admitted" unless root.intro_ids.empty?
order=intro::Order.new
raise "skipped Mom" if order.accept(452,[8027,22,17,8]) { raise "unearned scene" }
raise "Mom missing" unless order.accept(451,[8027,22,9,8]) { }
raise "wrong facing" if order.accept(452,[8027,22,17,2]) { raise "wrong pose" }
raise "Clavell missing" unless order.accept(452,[8027,22,17,8]) { }
raise "replayed Clavell" if order.accept(452,[8027,22,17,8]) { raise "replayed" }
gate=PaldeaA03pFirstMomBoot::DialogueGate.new(452)
begin
  gate.watch(Object.new,intro::LINES.fetch(451),true,nil) { raise "wrong scene entered" }
  raise "the Mom text was accepted for Clavell"
rescue RuntimeError => e
  raise unless e.message=="not the exact one-line Mom dialogue"
end
puts "MAPID_PALDEA_A03Q_TWO_DIALOGUES_EXACT_ORDER_QA_OK"
