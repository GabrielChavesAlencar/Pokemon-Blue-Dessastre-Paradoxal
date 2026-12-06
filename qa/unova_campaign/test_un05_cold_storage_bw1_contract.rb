require_relative "un05_cold_storage_bw1_contract"
m=BlueUnovaColdStorageBW1
raise "wrong listed Cold Storage groups" unless m::PARTIES.values.map { |r| r.map(&:first) }==
  [%i[SANDILE WATCHOG],%i[TRUBBISH],%i[LIEPARD],%i[WATCHOG SCRAGGY]]
raise "bad Cold Storage move sets" unless m::PARTIES.values.flatten(1).all? { |r| r.last.uniq.size==4 }
wins=[]
m::PARTIES.keys.reverse_each do |key|
  raise "Clay reached before all wins" if m.clay_arrival?(wins,partner_report:true)
  raise "loss credited" unless m.record(wins,key,region: :UNOVA,container_found:true,victory:false)==wins
  raise "wrong region credited" unless m.record(wins,key,region: :KANTO,container_found:true,victory:true)==wins
  raise "container not found credited" unless m.record(wins,key,region: :UNOVA,container_found:false,victory:true)==wins
  wins=m.record(wins,key,region: :UNOVA,container_found:true,victory:true)
  raise "replay credited" unless m.record(wins,key,region: :UNOVA,container_found:true,victory:true)==wins
end
raise "Clay gate missing" unless m.clay_arrival?(wins,partner_report:true) && !m.clay_arrival?(wins,partner_report:false)
puts "UNOVA_UN05_COLD_STORAGE_FOUR_PLASMA_BW1_SOURCE_ONLY battles=4 monsters=6 partner_report_separate=true native_tested=false"
