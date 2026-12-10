# Isolated observer event contract; the actual gate/map will still run in Game.exe.
module BlueKalosCamphrier
  def self.r05_open? = false
  def self.r06_open? = false
end
module BlueKalosPostViola
  def self.r04_open? = true
end
module BlueKalosNativeWalk
  @seen=[]
  def self.pos = [5099,0,18]
  def self.need(ok,why); raise why unless ok; end
  def self.mark(key,value); @seen << [key,value]; end
  def self.observe(_); end
  def self.seen = @seen
end
load File.expand_path(ARGV.fetch(0))
Probe=Struct.new(:method_id,:binding,:event) do
  define_method(:self) { BlueKalosCamphrier }
end
[:call,:return].each { |event| BlueKalosNativeWalk.observe(Probe.new(:r05_blocked,nil,event)) }
raise "This observer must witness both original callback boundaries" unless BlueKalosNativeWalk.seen==[
  ["r05_before_partner_closed","5099"],["r05_closed_dialog_complete","5099"]
]
puts "MAPID_WINDOWS_KALOS_R05_GATE_OBSERVER_CONTRACT_OK entry=1 return=1 native=false"
known=["I'm here to buy","I'm here to sell","No, thanks"]
raise "Physical shop selector should match only the witnessed menu order" unless
  BlueKalosNativeWalk.top_potion_menu?(known) &&
  !BlueKalosNativeWalk.top_potion_menu?(known.reverse) &&
  !BlueKalosNativeWalk.top_potion_menu?(["I'm here to buy","Leave"]) &&
  !BlueKalosNativeWalk.top_potion_menu?(["Buy","Sell","Quit"])
puts "MAPID_WINDOWS_KALOS_R05_POTION_MENU_CONTRACT_OK exact_native_labels=true wrong_order_rejected=true native=false"
obs=BlueKalosNativeWalk
plain=obs.squirtle_move_scores(40,40,10,10,10,10,false)
boosted=obs.squirtle_move_scores(40,40,10,10,10,10,true)
raised_defense=obs.squirtle_move_scores(40,40,10,10,obs.staged_move_stat(10,2),10,false)
lowered_attack=obs.squirtle_move_scores(40,40,obs.staged_move_stat(10,-2),10,10,10,false)
raise "Wrong stage scaling or native Fire comparison heuristic" unless
  plain==[40,30] && boosted==[40,45] && raised_defense==[20,30] && lowered_attack==[20,30] &&
  obs.staged_move_stat(9,1)==13 && obs.staged_move_stat(9,-1)==6 &&
  obs.staged_move_stat(9,7).nil?
puts "MAPID_WINDOWS_KALOS_R05_SQUIRTLE_TACTICS_CONTRACT_OK fire_stab_and_resistance=true blast_threshold_scoped=true stage_scaling=true native=false"
