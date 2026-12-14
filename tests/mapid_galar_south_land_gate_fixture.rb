require "json"
require "digest"
require_relative "../../scripts/regions/GalarNativeActionTransit"
require_relative "../../scripts/regions/GalarSouthTrail"
def ck(ok,msg);raise msg unless ok;end
r=JSON.parse(File.binread(File.join(ARGV.fetch(0),"receipt.json")))
ck(r["armed"]==false && r["prepared"]==6,"only complete unmounted dry fixture")
module BlueGalarRailEngineEnvelope
  def self.sha256(b);Digest::SHA256.hexdigest(b);end
end
module BlueRegions
  def self.snapshot;{"current"=>"GALAR"};end
end
module EventHandlers
  @hooks={}
  def self.add(key,name,hook);@hooks[[key,name]]=hook;end
  def self.emit(key,*args);@hooks.each{|(event,_),fn|fn.call(*args) if event==key};end
end
class Scene_Map
  def transfer_player
    id=$game_temp.player_new_map_id
    m=MockMap.new(0,{})
    EventHandlers.emit(:on_leave_map,id,m)
    m.map_id=id
    $game_map=m
    $game_player.x,$game_player.y,$game_player.direction=
      [$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction]
    $game_temp.player_transferring=false
    true
  end
end
MockMap=Struct.new(:map_id,:events)
Actor=Struct.new(:id,:map_id,:x,:y,:name,:trigger,:list)
Player=Struct.new(:id,:x,:y,:direction)
Interpreter=Struct.new(:actor) do
  def get_self;actor;end
  def running?;true;end
end
Sys=Struct.new(:map_interpreter)
Tmp=Struct.new(:player_transferring,:in_battle,:player_new_map_id,:player_new_x,:player_new_y,:player_new_direction)
pins=r["maps"].values.to_h{|m|[m["id"],m["candidate"]]}
rows=r["actions"].to_h do |key,v|
  x=v.transform_keys(&:to_sym)
  [key.to_sym,x.merge(reverse:x[:reverse].to_sym,sha256:pins.fetch(x[:map]))]
end
sig=->(items){
  parts=items.sort.map{|k,v|[k,v[:map],v[:id],v[:reverse],*v[:stand],*v[:action],v[:face],*v[:destination],v[:sha256]].join(",")}
  Digest::SHA256.hexdigest("galar:south-land:v1\n"+parts.join("\n"))
}
revision=r["geometry"]
BlueGalarSouthTrail.send(:remove_const,:PINS)
BlueGalarSouthTrail.const_set(:PINS,{revision=>sig.call(rows)}.freeze)
$PokemonGlobal=Object.new
$player=Player.new(84,0,0,2)
$game_player=$player
$game_system=Sys.new
$game_temp=Tmp.new(false,false)
$scene=Scene_Map.new
$map_factory=Object.new
travel=false
sonia=false
opts={revision:revision,seats:rows,verify_map:->(map,id,pin){map.map_id==id&&pins[id]==pin},
  read_starter:->(_){ {owner_id:84,personal_id:12} },rail_arrived:->(_){travel},meetup_ready:->(_){sonia},
  isolated:-> {true}}
wrong=rows.merge(meetup_to_rolling:rows[:meetup_to_rolling].merge(sha256:"0"*64))
ck(!BlueGalarSouthTrail.prepare(**opts.merge(seats:wrong)),"changed page digest admitted")
gate=BlueGalarSouthTrail.prepare(**opts)
ck(gate&&BlueGalarSouthTrail.publish!(gate),"could not bind reviewed transfers")
position=->(key){
  row=rows.fetch(key)
  list=[]
  actor=Actor.new(row[:id],row[:map],*row[:action],"GALAR_SOUTH_LAND_"+key.to_s.upcase,0,list)
  interp=Interpreter.new(actor)
  interp.instance_variable_set(:@list,list)
  $game_map=MockMap.new(row[:map],{actor.id=>actor})
  $game_system.map_interpreter=interp
  $game_player.x,$game_player.y,$game_player.direction=[*row[:stand],row[:face]]
  interp
}
issue=->(k){
  i=position.call(k)
  ck(gate.authorize!(k,i),"did not authorize correct Action #{k}")
  $game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction=
    rows.fetch(k).fetch(:destination)
  $game_temp.player_transferring=true
  $scene.transfer_player
  ck([$game_map.map_id,$game_player.x,$game_player.y,$game_player.direction]==rows[k][:destination],"wrong reciprocal landing")
}
start=:meetup_to_rolling
ck(!gate.authorize!(start,position.call(start)),"travel before legitimate train")
travel=true
ck(!gate.authorize!(start,position.call(start)),"travel without Meetup story")
sonia=true
ck(!gate.authorize!(:east_to_motostoke,position.call(:east_to_motostoke)),"skipped Rolling and East Lake")
[start,:rolling_to_east,:east_to_motostoke,:motostoke_to_east,:east_to_rolling,:rolling_to_meetup].each{|k|issue.call(k)}
ck(gate.reached_city?($PokemonGlobal),"return erased legitimate city arrival")
original=$PokemonGlobal
$PokemonGlobal=Object.new
ck(!gate.reached_city?($PokemonGlobal),"another profile gained the city receipt")
$PokemonGlobal=original
puts "MAPID_GALAR_G02_SOUTH_LAND_GATE_FIXTURE_OK reciprocal=6 blocked_before_sonia=true separate_owner=true native=false"
