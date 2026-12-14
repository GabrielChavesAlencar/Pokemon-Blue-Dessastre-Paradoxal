require "digest"
require "json"
require_relative "../scripts/regions/GalarHulburyRetaliateGift"
module BlueGalarRailEngineEnvelope
  def self.sha256(b);Digest::SHA256.hexdigest(b);end
end
root=ARGV.fetch(0)
report=JSON.parse(File.binread(File.join(root,"receipt.json")))
def ck(ok);raise "Hulbury signed interior Action failed" unless ok;end
ck(report.values_at("armed","game_map_ids","doors_opened","native","installer")==[false,0,0,false,false])
room_ids={lobby:7310,mission:7311,arena:7312,captains_table:7313}.freeze # disposable fixture only
seats=report["rooms"].to_h do |k,r|
  ck(r["map_id"].nil?&&Digest::SHA256.file(File.join(root,k+".candidate.rxdata")).hexdigest==r["after"])
  [k.to_sym,r["actors"].to_h{|n,x|[n.to_sym,x.transform_keys(&:to_sym)]}]
end
signing=seats.sort.flat_map do |role,actors|
  actors.sort.map{|key,row|[role,room_ids.fetch(role),key,row[:event],*row[:tile],*row[:stand],row[:face],row[:name]].join(",")}
end
seal=Digest::SHA256.hexdigest((["galar:hulbury:interior:v1"]+signing).join("\n"))
cohort=Digest::SHA256.hexdigest(File.binread(File.join(root,"receipt.json")))
script=File.binread(File.join(__dir__,"../scripts/regions/GalarHulburyInteriorActions.rb"))
ck(script.scan("  PINS={}.freeze").size==1)
eval(script.sub("  PINS={}.freeze",%Q(  PINS={"#{cohort}"=>"#{seal}"}.freeze)),TOPLEVEL_BINDING,"GalarHulburyInteriorActions.rb",1)
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:id,:map_id,:name,:trigger,:x,:y,:list)
Inter=Struct.new(:actor) do
  def get_self;actor;end
  def running?;true;end
end
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(61)
$game_player=Struct.new(:x,:y,:direction).new
$game_system=Struct.new(:map_interpreter).new
$game_temp=Struct.new(:in_battle,:player_transferring).new(false,false)
who=[$PokemonGlobal,$player,$player.id,314].freeze
ready=true
stadium=false
qualified=false
badge=false
completed=false
dialogues=0
retaliate=BlueGalarHulburyRetaliateGift::ITEM
gift=Struct.new(:id,:move,:field_use,:consumable,:pocket).new(retaliate,:RETALIATE,3,false,9)
legacy=gift.class.new(:TM79,:DARKPULSE,5,true,9)
bag=Struct.new(:refuse,:entries) do
  def quantity(k);entries.fetch(k,0);end
  def add_all(k,n);return false if refuse;entries[k]=quantity(k)+n;true;end
  def remove_all(k,n);entries[k]=quantity(k)-n;true;end
end.new(true,{TM79:1})
driver=nil
reward=BlueGalarHulburyRetaliateGift.bind(owner:->{who},ready:->(_){completed&&badge},
  verify_contact:->(p,id){driver.verified_gift?(p,id)},catalog:->(id){id==retaliate ? gift : legacy},bag:->(_){bag})
factory=BlueGalarHulburyInteriorActions
inputs={revision:cohort,room_ids:room_ids,seats:seats,owner:->{who},isolated:->{ready},
  map_attest:->(m,role,rev){m.map_id==room_ids[role]&&rev==cohort},stadium:->(_,id){stadium&&id==who},
  valve:->(key,_,id,_r){key==:red_1&&id==who},battle:->(*_){:battle_witness_present},
  dialogue:->(key,*_){dialogues+=1;key==:rose_and_sonia_lunch&&qualified},
  story_allowed:->(key){badge&&(key==:captains_table||completed&&key==:retaliate_reward)},
  record_lunch:->(p){driver.verified_lunch?(p,who)&&!(completed==true)&&(completed=true)},
  reward:reward.method(:claim!).to_proc}
ck(!factory.prepare(**inputs.merge(revision:"a"*64)))
driver=factory.prepare(**inputs)
ck(driver&&factory.publish!(driver))
page=->(role,key){
  r=seats.fetch(role).fetch(key)
  e=Actor.new(r[:event],room_ids[role],r[:name],0,*r[:tile],[])
  $game_map=Map.new(room_ids[role],{e.id=>e})
  $game_player.x,$game_player.y,$game_player.direction=[*r[:stand],r[:face]]
  i=Inter.new(e);i.instance_variable_set(:@list,e.list);$game_system.map_interpreter=i
}
i=page.call(:mission,:red_1)
ck(factory.interact!(:mission,:red_1,i)==:closed)
stadium=true
ck(factory.interact!(:mission,:red_1,i)==:turned)
$game_player.direction=0
ck(factory.interact!(:mission,:red_1,i)==:closed)
i=page.call(:captains_table,:sonia_lunch)
ck(factory.interact!(:captains_table,:sonia_lunch,i)==:closed&&dialogues==0)
badge=true
ck(factory.interact!(:captains_table,:sonia_lunch,i)==:closed&&dialogues==1&&!completed)
qualified=true
ck(factory.interact!(:captains_table,:sonia_lunch,i)==:retry&&dialogues==2&&completed&&bag.quantity(retaliate)==0)
bag.refuse=false
ck(factory.interact!(:captains_table,:sonia_lunch,i)==:granted&&dialogues==2&&bag.quantity(retaliate)==1)
ck(factory.interact!(:captains_table,:sonia_lunch,i)==:already_claimed&&bag.quantity(retaliate)==1&&bag.quantity(:TM79)==1)
$PokemonGlobal=Object.new
ck(factory.interact!(:captains_table,:sonia_lunch,i)==:closed)
puts "MAPID_GALAR_G03_HULBURY_INTERIOR_ACTIONS_FIXTURE_OK signed=true valve=true lunch=true retry=true native=false"
