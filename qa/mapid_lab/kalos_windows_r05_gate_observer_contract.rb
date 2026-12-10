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
