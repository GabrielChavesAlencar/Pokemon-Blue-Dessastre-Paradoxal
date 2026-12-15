# Read approved stock species catalog; fixtures only, no game starts.
require "digest"
require "json"
def ck(v,m);raise ArgumentError,m unless v;end
out,stock=ARGV
r=JSON.parse(File.binread(File.join(out,"receipt.json")))
header=File.binread(File.join(out,"candidate-only-galar-route8-hidden.rb"))
ck(Digest::SHA256.hexdigest(header)==r["compound_source_script_sha256"]&&
   r.values_at("map","native","armed","native_pbs_written","step_chance")==[7018,false,false,false,nil],"source must remain sealed")
module GameData;class Species;end;end
raw=File.binread(File.join(stock,"Data/species.dat"))
ck(Digest::SHA1.hexdigest("blob #{raw.bytesize}\0"+raw)=="ee2e2fe4380a1d07ae63d44aa03e4d40ea1c5f2d","wrong composed stock species table")
species=Marshal.load(raw)
original=species.fetch(:DARUMAKA)
ck(original.instance_variable_get(:@form)==0&&original.instance_variable_get(:@types)==[:FIRE],
   "base Darumaka must never fill the Galarian row")
actual=species.select do |key,row|
  form=row.instance_variable_get(:@form)
  name=row.instance_variable_get(:@real_form_name)||row.instance_variable_get(:@form_name)
  row.instance_variable_get(:@species)==:DARUMAKA&&form.is_a?(Integer)&&form>0&&
    key==:"DARUMAKA_#{form}"&&name.to_s.match?(/galar/i)&&row.instance_variable_get(:@types)==[:ICE]
end
ck(actual.size==1,"there is no single exact stock Galarian-Ice Darumaka form")
regional_key,regional_entry=actual.first
native_form=regional_entry.instance_variable_get(:@form)
module_m=Module.new
module_m.module_eval(header,"candidate-only-galar-route8-hidden.rb",1)
m=module_m.const_get(:BlueGalarRoute8HiddenSource)
table_rows=m::POOLS.values.flat_map(&:values).flatten(1)
ck(table_rows.map{|r|r[0]}.uniq.all?{|key|species.key?(key)},"source stock is missing a named original species")
stock_form=->(sp,f){
  if f==:base
    species[sp]&.instance_variable_get(:@form)==0 ? 0 : nil
  elsif f==:galarian&&sp==:DARUMAKA
    native_form
  end
}
map=Struct.new(:map_id,:tag) do
  def terrain_tag(*_);Struct.new(:id).new(tag);end
end
$game_map=map.new(7018,:TallGrass)
$game_player=Struct.new(:x,:y).new
$player=Object.new;$PokemonGlobal=Object.new
valid=true;match=true;missing=false;version=:sword
h=r["map_coordinate_partitions"].transform_keys(&:to_sym)
args={revision:r["revision"],map_pin:r["map_pin"],role_pin:r["role_pin"],habitats:h,
  eligible:->(g,p){valid&&g.equal?($PokemonGlobal)&&p.equal?($player)},
  verify:->(m,id,a,b){match&&m.equal?($game_map)&&id==7018&&a==r["map_pin"]&&b==r["role_pin"]},
  edition:->(_){version},registered:->(sp,f){missing&&f==:galarian ? 0 : stock_form.call(sp,f)}}
v=m.prepare(**args)
ck(v,"authentic habitat/cohort would not bind in detached fixture")
missing=true
ck(!m.prepare(**args),"base Darumaka was allowed to substitute")
missing=false
ck(!m.prepare(**args.merge(role_pin:"a"*64))&&!m.prepare(**args.merge(habitats:h.merge(frost:h[:frost][1..]))),
   "bad role or truncated habitat mounted")
set=->(p){$game_player.x,$game_player.y=p}
go=->(p){set.call(p);v.table(:hidden_land,p)}
dr=[:DARUMAKA,native_form,5,38,41]
sword_f=[:DELIBIRD,0,10,38,41]
shield_f=[:DELIBIRD,0,15,38,41]
results={}
[:sword,:shield].each do |e|
  version=e
  groups={}
  [:scrub,:frost].each do |z|
    pools=h[z].map{|p|go.call(p)}
    ck(pools.uniq.size==1&&pools.first&.sum{|q|q[2]}==100,"one exact hidden pool required per original coordinate")
    groups[z]=pools.first
  end
  f=groups[:frost];d=groups[:scrub]
  ck(d.size==8&&!d.any?{|t|t[0]==:DARUMAKA}&&d.all?{|q|q[3,2]==[38,40]}&&
     f.all?{|q|q[3,2]==[38,41]}&&
     (e==:sword ? f.include?(dr)&&f.include?(sword_f) : !f.any?{|q|q[0]==:DARUMAKA}&&f.include?(shield_f)),
     "edition zones or original Galarian Darumaka profile mixed")
  results[e]=groups
end
frost=h[:frost].first
ck(!go.call([29,71]),"ordinary paved tile acquired a pool")
set.call(frost)
ck(!v.table(:visible_field,frost)&&!v.table(:curry,frost)&&!v.table(:hidden_land,h[:scrub].first),"unproved method or off-player tile")
$game_map.tag=:Bridge
ck(!go.call(frost),"tag overlap cannot inject grass")
$game_map.tag=:TallGrass
version=:other
ck(!go.call(frost),"unvalidated edition")
version=:sword
$game_map.map_id=7019
ck(!go.call(frost),"cross-region fallback")
$game_map.map_id=7018
valid=false
ck(!go.call(frost),"ineligible save surfaced pool")
valid=true;match=false
ck(!go.call(frost),"unproved map/role surfaced pool")
File.write(File.join(out,"resolved-pools.json"),JSON.generate({map:7018,native:false,launch_permitted:false,step_chance:nil,
  body_sha256:r["map_pin"],habitat_signature:r["exact_mask_signature"],stock_species_blob:Digest::SHA1.hexdigest("blob #{raw.bytesize}\0"+raw),
  registered_galarian_species:regional_key,registered_galarian_form:native_form,
  signed_coordinate_counts:{scrub:h[:scrub].size,frost:h[:frost].size},original_hidden_pools:results,
  range_is_inclusive:true,weights_conditioned_on_encounter:true,encounters_mounted:false})+"\n")
puts "MAPID_GALAR_G05_ROUTE8_ORIGINAL_SPLIT_HIDDEN_POOLS_FIXTURE_OK scrub=74 frost=36 pools=3 galarian_form=#{native_form} step_chance=absent off_habitat_blocked=true native=false"
