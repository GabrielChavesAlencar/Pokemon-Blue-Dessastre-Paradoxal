require_relative "../scripts/regions/GalarRoute3WildSource"
cells={mine:(0...42).map{|i|[i%7,i/7]},motostoke:(0...75).map{|i|[20+i%15,i/15]}}
Map=Struct.new(:map_id) do
  def terrain_tag(*xy); Struct.new(:id).new(xy==[20,0] ? :Road : :TallGrass); end
end
$game_map=Map.new(7013)
$PokemonGlobal=Object.new
$player=Object.new
edition=:sword
ready=false
w=BlueGalarRoute3WildSource.bind(cells:cells,map_pin:"c"*64,verify_map:->(m,h){m.equal?($game_map)&&h=="c"*64},
  edition:->(_){edition},ready:->(_,_){ready})
def ck(v); raise "Route 3 wild habitat or edition leak" unless v; end
ck(w&&!w.table(:hidden_land,[2,0]))
ready=true
ck(!w.table(:visible_field,[20,0])&&!w.table(:visible_field,[49,28])&&!w.table(:berry_tree,[2,0]))
ck(w.table(:hidden_land,[2,0])==w.table(:hidden_land,[21,0]))
ck(w.table(:visible_field,[2,0]).map(&:first)==[:ROLYCOLY,:TRUBBISH])
east=w.table(:visible_field,[21,0])
ck(east.map{|r|r[2]}.sum==100&&east.any?{|r|r[0]==:VULPIX}&&
  east.find{|r|r[0]==:ZIGZAGOON}[1]==:galarian)
edition=:shield
ck(w.table(:visible_field,[21,0]).any?{|r|r[0]==:GROWLITHE}&&!w.table(:visible_field,[21,0]).any?{|r|r[0]==:VULPIX})
pbs=File.read("qa/mapid_lab/galar_route03_pbs/encounters_galar_route03_hidden.txt")
ck(pbs.include?("[7013,0]")&&pbs.lines.map(&:strip).include?("Land")&&
  pbs.scan(/^\s*([0-9]+),([A-Z]+),([0-9]+),([0-9]+)$/).map{|n,s,l,h|[s.to_sym,:base,n.to_i,l.to_i,h.to_i]}==BlueGalarRoute3WildSource::HIDDEN)
$game_map=Map.new(7002)
ck(!w.table(:hidden_land,[21,0]))
puts "MAPID_GALAR_G03_ROUTE3_METHOD_AND_EDITION_SOURCE_OK native=false installer=false"
