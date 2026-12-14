require_relative "../scripts/regions/GalarHulburyStory"
require_relative "../scripts/regions/GalarHulburyNativeContacts"
require "digest"
require "json"
def ck(x);raise "signed Hulbury exterior Action source contract failed" unless x;end

root=ARGV.fetch(0)
raw=File.binread(File.join(root,"story-contact-blueprint.json"))
proof=JSON.parse(File.binread(File.join(root,"receipt.json")))
p=JSON.parse(raw)
pin=proof.fetch("story_contact_blueprint_sha256")
ck(Digest::SHA256.hexdigest(raw)==pin&&proof["town_events"]==0&&proof["dry_steps"]==67)
{"Map7004.rxdata"=>"map_sha256","HulburyRole.rxdata"=>"role_sha256","QA_Galar03_Hulbury.png"=>"atlas_sha256"}.each do |name,key|
  ck(Digest::SHA256.file(File.join(root,name)).hexdigest==proof[key]&&p[key]==proof[key])
end
p.fetch("contacts").each do |key,row|
  ck(row.reject{|k,_|k=="event_name"}==proof.fetch("story_contact_candidates").fetch(key)&&
     row["event_id"].nil?&&row["action_active"]==false)
end

module BlueRegions
  def self.snapshot;{"current"=>$region};end
end
A=Struct.new(:x,:y,:direction)
M=Struct.new(:map_id,:width,:height,:events)
E=Struct.new(:id,:map_id,:x,:y,:name,:trigger,:list)
S=Struct.new(:map_interpreter)
T=Struct.new(:in_battle,:player_transferring)
class CityFixtureInterpreter
  def initialize(event,list=event.list);@event,@list=event,list;end
  def get_self;@event;end
  def running?;true;end
end
$region="GALAR"
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(79)
$game_player=A.new(0,0,2)
$game_system=S.new(nil)
$game_temp=T.new(false,false)
# These IDs belong only to the fixture; neither has been allocated to a game.
ids={nessa_lighthouse:97,hop_after_nessa:105}
keys=ids.keys
actors=keys.to_h do |k|
  row=p.fetch("contacts").fetch(k.to_s)
  [k,E.new(ids.fetch(k),7004,*row.fetch("actor"),row.fetch("event_name"),0,[[:comment,k],[:end]])]
end
city=M.new(7004,56,50,actors.values.to_h{|a|[a.id,a]})
$game_map=city
stand=->(k){
  row=p.fetch("contacts").fetch(k.to_s)
  $game_player.x,$game_player.y=row.fetch("stand")
  $game_player.direction=row.fetch("facing")
  $game_system.map_interpreter=CityFixtureInterpreter.new(actors.fetch(k))
}
expected_geometry=p.values_at("map_sha256","role_sha256","atlas_sha256")
owner=-> {[$PokemonGlobal,$player,$player.id,0x12345678]}
arrived=false
badge=false
armed=false
attested=true
complete=false
mutate=nil
calls=[]
lunch_proof=nil
params={payload:raw,pin:pin,actor_ids:ids,verify_map:->(map,geo,seats) {
          attested&&map.equal?(city)&&geo==expected_geometry&&
            seats.transform_values{|r|r.fetch(:event_id)}==ids },
        owner:owner,arrival:->(_){arrived},water_badge:->(_){badge},outer_ready:-> {armed},
        attest_lunch:->(p,_){p.equal?(lunch_proof)},
        dialogue:->(k,_,_) {
          calls<<k
          $game_player.direction=($game_player.direction==2 ? 4 : 2) if mutate==:face
          $player=$player.dup if mutate==:owner
          complete }}
mount=BlueGalarHulburyNativeContacts
ck(!mount.prepare(**params.merge(pin:"0"*64)))
wet=JSON.generate(p.merge("restaurant_active"=>true))
ck(!mount.prepare(**params.merge(payload:wet,pin:Digest::SHA256.hexdigest(wet))))
flow=mount.prepare(**params)
ck(flow&&!flow.mission_entry_ready?&&!flow.lunch_prerequisite?)
nessa=:nessa_lighthouse
hop=:hop_after_nessa
i=stand.call(nessa)
original=Marshal.dump($PokemonGlobal)
ck(flow.interact!(nessa,i)==:blocked&&calls.empty?)
armed=true
ck(flow.interact!(nessa,i)==:blocked&&calls.empty?)
arrived=true
fake=CityFixtureInterpreter.new(actors.fetch(nessa),actors.fetch(nessa).list.dup)
$game_system.map_interpreter=fake
ck(flow.interact!(nessa,fake)==:blocked&&calls.empty?)
i=stand.call(nessa)
attested=false
ck(flow.interact!(nessa,i)==:blocked&&calls.empty?)
attested=true
ck(flow.interact!(nessa,i)==:incomplete&&Marshal.dump($PokemonGlobal)==original)
complete=true
mutate=:face
ck(flow.interact!(nessa,i)==:blocked&&Marshal.dump($PokemonGlobal)==original)
mutate=:owner
i=stand.call(nessa)
ck(flow.interact!(nessa,i)==:blocked&&Marshal.dump($PokemonGlobal)==original)
mutate=nil
i=stand.call(hop)
badge=true
ck(flow.interact!(hop,i)==:blocked&&!flow.lunch_prerequisite?)
badge=false
i=stand.call(nessa)
ck(flow.interact!(nessa,i)==:progressed&&flow.mission_entry_ready?&&
   flow.interact!(nessa,i)==:blocked&&!flow.lunch_prerequisite?)
i=stand.call(hop)
ck(flow.interact!(hop,i)==:blocked)
badge=true
ck(flow.interact!(hop,i)==:blocked&&flow.lunch_prerequisite?&&!flow.story_allowed?(:mine2))
ck(flow.interact!(:rose_and_sonia_lunch,i)==:blocked)
lunch_proof={owner:$player.id,starter:0x12345678,completed:true,map:7300,role: :captains_table}.freeze
ck(!flow.record_lunch!(lunch_proof)) # Exterior can't complete the scene.
$game_map=M.new(7300,10,10,{})
ck(!flow.record_lunch!(lunch_proof.dup.freeze)&&flow.record_lunch!(lunch_proof)&&!flow.record_lunch!(lunch_proof))
ck(flow.story_allowed?(:retaliate_reward)&&!flow.story_allowed?(:mine2))
$game_map=city
i=stand.call(hop)
ck(flow.interact!(hop,i)==:progressed&&flow.story_allowed?(:mine2)&&flow.interact!(hop,i)==:blocked)
packed=Marshal.dump($PokemonGlobal)
$PokemonGlobal=Marshal.load(packed)
ck(flow.mission_entry_ready?&&flow.lunch_prerequisite?&&Marshal.dump($PokemonGlobal)==packed)
$region="KANTO"
ck(!flow.mission_entry_ready?&&!flow.lunch_prerequisite?)
puts "MAPID_GALAR_G03_HULBURY_NATIVE_CONTACT_SOURCE_OK exterior_actions=2 same_owner=true ordered=true restaurant_sealed=true event_ids_allocated=0 native=false"
