require "digest"
require "json"
require_relative "../scripts/regions/GalarNativeActionTransit"
require_relative "../scripts/regions/GalarHammerlockeVaultStory"
require_relative "../scripts/regions/GalarHammerlockeVaultCast"
require_relative "../scripts/regions/GalarVaultEntrance"

module BlueGalarRailEngineEnvelope
  def self.sha256(x);Digest::SHA256.hexdigest(x);end
end
def ck(ok,msg);raise msg unless ok;end
stamp=JSON.parse(File.binread(File.join(ARGV.fetch(0),"receipt.json")))
ck(stamp["road_seats_preserved"]&&!stamp["mounted"]&&!stamp["route6_authorized"],"wrong stage")
roles={raihan:7005,enter:7005,leave:7034}
rows=roles.to_h do |key,id|
  c=stamp.fetch(key.to_s)
  [key,{map:id,id:c["id"],xy:c["xy"],stand:c["stand"],face:c["face"],landing:c["destination"]||[]}]
end
pins={7005=>stamp["city_after"],7034=>stamp["vault_after"]}
order=rows.sort.map{|k,r|[k,r[:map],r[:id],*r[:xy],*r[:stand],r[:face],*r[:landing]].join(",")}
rev=stamp["city_before"]
BlueGalarVaultEntrance.send(:remove_const,:PINS)
BlueGalarVaultEntrance.const_set(:PINS,{rev=>Digest::SHA256.hexdigest((["galar:hammerlocke:vault:v1",pins[7005],pins[7034]]+order).join("\n"))}.freeze)
module EventHandlers
  @h={}
  def self.add(key,name,thing);@h[[key,name]]=thing;end
  def self.emit(key,*a);@h.each{|(step,_),fn|fn.call(*a) if key==step};end
end
M=Struct.new(:map_id,:events)
class Scene_Map
  def transfer_player
    mid=$game_temp.player_new_map_id
    m=M.new(0,{})
    EventHandlers.emit(:on_leave_map,mid,m)
    m.map_id=mid;$game_map=m
    $game_player.x,$game_player.y,$game_player.direction=
       [$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction]
    $game_temp.player_transferring=false
    true
  end
end
class FixtureBag
  def initialize;@n=0;end
  def quantity(_);@n;end
  def add_all(_,i);@n+=i;true;end
  def remove_all(_,i);@n-=i;true;end
end
Actor=Struct.new(:id,:map_id,:name,:trigger,:x,:y,:list)
I=Struct.new(:actor) do
  def get_self;actor;end
  def running?;true;end
end
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(92)
$game_player=Struct.new(:x,:y,:direction).new
$game_system=Struct.new(:map_interpreter).new
$game_temp=Struct.new(:in_battle,:player_transferring,:player_new_map_id,:player_new_x,:player_new_y,:player_new_direction).new(false,false)
$scene=Scene_Map.new;$map_factory=Object.new
qualified=false
awards=0
bag=FixtureBag.new
b=BlueGalarVaultEntrance.prepare(revision:rev,rows:rows,map_hashes:pins,
  owner:-> {[$PokemonGlobal,$player,$player.id,812]},badge:->(_){qualified},
  verify_map:->(m,id,p){m.map_id==id&&pins[id]==p},
  dialogue:->(_k,_i){true},card_award:->(*_){awards+=1;true},bag:->(_){bag},isolated:-> {true})
ck(b&&BlueGalarVaultEntrance.publish!(b),"fixture adapter refused exact seats")
position=->(key) do
  s=rows[key]
  id,mid=s.values_at(:id,:map)
  name=key==:raihan ? "GALAR_HAMMERLOCKE_RAIHAN_VAULT" : "GALAR_VAULT_"+key.to_s.upcase
  list=[];act=Actor.new(id,mid,name,0,*s[:xy],list)
  $game_map=M.new(mid,{id=>act})
  i=I.new(act);i.instance_variable_set(:@list,list)
  $game_system.map_interpreter=i
  $game_player.x,$game_player.y,$game_player.direction=[*s[:stand],s[:face]]
  i
end
ck(!b.raihan!(position.call(:raihan)),"card awarded without badge")
qualified=true
ck(!b.authorize!(:enter,position.call(:enter))&&!b.route6_ready?($PokemonGlobal),"allowed gate before card")
ck(b.raihan!(position.call(:raihan))&&b.raihan!(position.call(:raihan))&&awards==1,"card contact repeated")
cross=->(k) {
  ck(b.authorize!(k,position.call(k)),"signed door unavailable")
  $game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction=
    rows.fetch(k)[:landing]
  $game_temp.player_transferring=true
  $scene.transfer_player
  ck([$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]==rows.fetch(k)[:landing],"wrong landing")
}
cross.call(:enter)
ck(!b.route6_ready?($PokemonGlobal),"walking into the room magically granted the tapestries")
list=[];s=Actor.new(7542,7034,"GALAR_VAULT_SONIA_TAPESTRIES",0,17,6,list)
$game_map.events[7542]=s; i=I.new(s);i.instance_variable_set(:@list,list)
$game_system.map_interpreter=i; $game_player.x,$game_player.y,$game_player.direction=[17,7,8]
ck(BlueGalarHammerlockeVaultCast.sonia!(i)==:granted&&b.route6_ready?($PokemonGlobal)&&bag.quantity(:REVIVE)==2,
   "verified Sonia Action failed")
cross.call(:leave)
$PokemonGlobal=Object.new
ck(!b.route6_ready?($PokemonGlobal),"another profile inherited the Vault gate")
puts "MAPID_GALAR_G04_VAULT_GATE_FIXTURE_OK raihan_once=true sonia_required=true reciprocal=2 native=false"
