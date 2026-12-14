require "json"
require "digest"
result=File.expand_path(ARGV.fetch(0))
load File.join(result,"GalarRoute2WildSource.rb")
module BlueGalarRailEngineEnvelope
  def self.sha256(b);Digest::SHA256.hexdigest(b);end
end
r=JSON.parse(File.binread(File.join(result,"receipt.json")))
def need(ok,why);raise why unless ok;end
need(r["grass"].size==r["effective_ground_grass"]&&r["original_any_layer_grass"]==95&&!r["armed"]&&!r["field_methods_active"]&&r["spawn_rate"].nil?,"wrong candidate source")
MockGrass=Struct.new(:map_id,:tag) do
  def terrain_tag(*);Struct.new(:id).new(tag);end
end
$game_map=MockGrass.new(7012,:TallGrass)
$game_player=Object.new
$player=Object.new
$PokemonGlobal=Object.new
edition=:sword
ready=false
params={revision:r["revision"],map_pin:r["map_sha256"],grass:r["grass"],width:r["size"][0],height:r["size"][1],
  verify:->(m,n,hash){m.equal?($game_map)&&n==7012&&hash==r["map_sha256"]},
  eligible:->(meta,owner){ready&&meta.equal?($PokemonGlobal)&&owner.equal?($player)},edition:->(_){edition}}
need(!BlueGalarRoute2WildSource.prepare(**params.merge(grass:r["grass"].reverse.drop(1))),"incomplete mask accepted")
bound=BlueGalarRoute2WildSource.prepare(**params)
need(bound&&!bound.table(:hidden_land,r["grass"].first),"unready owner triggered wild encounter table")
ready=true
tile=r["grass"].first
s=bound.table(:hidden_land,tile)
v=bound.table(:visible_field,tile)
edition=:shield
h=bound.table(:hidden_land,tile)
need(s.sum{|v|v[2]}==100&&h.sum{|v|v[2]}==100&&v.sum{|p|p[2]}==100&&
     s.map(&:first).include?(:SEEDOT)&&!s.map(&:first).include?(:LOTAD)&&
     h.map(&:first).include?(:LOTAD)&&!h.map(&:first).include?(:SEEDOT),"incorrect Sword/Shield species shares")
need(v.any?{|p|p[0,2]==[:ZIGZAGOON,:galarian]}&&!bound.table(:fishing,tile)&&!bound.table(:hidden_land,[-1,-1]),
     "wrong method, variant or authored cell")
$game_map.tag=:None
need(!bound.table(:visible_field,tile),"decor instead of native grass")
puts "MAPID_GALAR_G02_ROUTE2_WILD_FIXTURE_OK two_editions=true water_excluded=true native=false"
