require "digest"
require "json"
module BlueGalarRailEngineEnvelope
  def self.sha256(b);Digest::SHA256.hexdigest(b);end
end
Map=Struct.new(:map_id,:tag) do
  def terrain_tag(*_);Struct.new(:id).new(tag);end
end
def check(ok,msg);raise msg unless ok;end
dir=ARGV.fetch(0)
r=JSON.parse(File.binread(File.join(dir,"receipt.json")))
src=File.binread(File.join(dir,"GalarRoute5WildSource.rb"))
module GameData
  class Species;end
end
spraw=File.binread(File.join(ARGV.fetch(1),"Data/species.dat"))
check(Digest::SHA1.hexdigest("blob #{spraw.bytesize}\0"+spraw)=="ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d","stock species changed")
species=Marshal.load(spraw)
stock_form=->(s,f){
  if f==:base
    species.key?(s)
  elsif f==:galarian&&s==:FARFETCHD
    row=species[:FARFETCHD_1]
    row&&row.instance_variable_get(:@species)==s&&row.instance_variable_get(:@form)==1
  else
    false
  end
}
check(Digest::SHA256.hexdigest(src)==r["script_sha256"]&&r.values_at("native","armed")==[false,false],"unverified fixture")
eval(src,TOPLEVEL_BINDING,"GalarRoute5WildSource.rb",1)
$game_map=Map.new(7015,:TallGrass)
$game_player=Object.new
$player=Object.new
$PokemonGlobal=Object.new
edition=:sword
eligible=true
verify=true
forms=true
args={revision:r["revision"],map_pin:r["map_pin"],grass:r["grass"],width:r["width"],height:r["height"],
  verify:->(m,id,h){verify&&m.equal?($game_map)&&id==r["map"]&&h==r["map_pin"]},
  eligible:->(g,p){eligible&&g.equal?($PokemonGlobal)&&p.equal?($player)},edition:->(_){edition},
  registered:->(s,f){stock_form.call(s,f)==true&&(forms || [s,f]!=[:FARFETCHD,:galarian])}}
candidate=BlueGalarRoute5WildSource.prepare(**args)
check(candidate,"could not arm exact receipt in fixture")
forms=false
check(!BlueGalarRoute5WildSource.prepare(**args),"missing Galarian Farfetch'd form accepted")
check(!BlueGalarRoute5WildSource.prepare(**args.merge(grass:r["grass"][1..])),"truncated habitat accepted")
pos=r["grass"][0]
hidden=->(){candidate.table(:hidden_land,pos)}
visible=->(){candidate.table(:visible_field,pos)}
check(hidden.call.sum{|a|a[2]}==100&&visible.call.sum{|a|a[2]}==100&&
  hidden.call.include?([:NUZLEAF,:base,20,16,18])&&
  visible.call.include?([:FARFETCHD,:galarian,5,19,21])&&
  !hidden.call.any?{|a|a[0]==:FARFETCHD},"Sword method/edition overlap")
edition=:shield
check(hidden.call.sum{|a|a[2]}==100&&visible.call.sum{|a|a[2]}==100&&
  hidden.call.include?([:LOMBRE,:base,20,16,18])&&visible.call.include?([:MINCCINO,:base,20,19,21])&&
  !visible.call.any?{|a|a[0]==:FARFETCHD},"Shield method/edition overlap")
check(!candidate.table(:fishing,pos)&&!candidate.table(:hidden_land,[-1,-1]),"invalid method or coordinates")
$game_map.tag=:Bridge
check(!hidden.call,"bridge triggered wildlife")
$game_map.tag=:TallGrass
eligible=false
check(!hidden.call,"ineligible save triggered wildlife")
eligible=true;verify=false
check(!hidden.call,"different map proof triggered wildlife")
puts "MAPID_GALAR_G04_ROUTE5_WILD_CATALOG_FIXTURE_OK editions=2 methods=2 off_habitat_blocked=true native=false"
