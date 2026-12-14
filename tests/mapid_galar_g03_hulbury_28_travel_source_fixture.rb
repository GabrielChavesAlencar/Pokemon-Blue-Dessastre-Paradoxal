require "digest"
require "json"
require_relative "../scripts/regions/GalarNativeActionTransit"
module BlueGalarRailEngineEnvelope
  def self.sha256(b);Digest::SHA256.hexdigest(b);end
end
module BlueRegions
  def self.snapshot;{"current"=>"GALAR"};end
end
module EventHandlers
  @hooks={}
  def self.add(event,id,fn);@hooks[[event,id]]=fn;end
  def self.fire(event,*args);@hooks.each{|(e,_),fn|fn.call(*args) if e==event};end
end
Map=Struct.new(:map_id,:events)
Actor=Struct.new(:id,:map_id,:name,:trigger,:x,:y,:list)
Interpreter=Struct.new(:actor) do
  def get_self;actor;end
  def running?;true;end
end
class Scene_Map
  def transfer_player
    hit=[$game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction]
    origin=Map.new(0,{})
    EventHandlers.fire(:on_leave_map,hit[0],origin)
    origin.map_id=hit[0]
    $game_map=origin
    $game_player.x,$game_player.y,$game_player.direction=hit[1,3]
    $game_temp.player_transferring=false
    true
  end
end
def check(ok,msg);raise msg unless ok;end
def sha(raw);Digest::SHA256.hexdigest(raw);end

root=ARGV.fetch(0)
r=JSON.parse(File.binread(File.join(root,"receipt.json")))
src=File.binread(File.join(root,"GalarHulburyInteriorTravel.rb"))
check(sha(src)==r["script"]&&r.values_at("native","armed")==[false,false],"wrong sealed travel input")
eval(src,TOPLEVEL_BINDING,"GalarHulburyInteriorTravel.rb",1)
rows=r["records"].to_h{|k,v|[k.to_sym,v.transform_keys(&:to_sym)]}
roles=r["roles"].transform_keys(&:to_sym)
maps=r["map_pins"].transform_keys(&:to_i)
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(88)
$game_player=Struct.new(:x,:y,:direction).new
$game_system=Struct.new(:map_interpreter).new
$game_temp=Struct.new(:in_battle,:player_transferring,:player_new_map_id,:player_new_x,:player_new_y,:player_new_direction).new(false,false)
$scene=Scene_Map.new
$map_factory=Object.new
who=[$PokemonGlobal,$player,$player.id,456].freeze
nessa=false;badge=false;solved=false;qualified=true
arrivals=[]
check(BlueGalarNativeActionTransit.configure!(scope: :ceremony,cohort:r["cohort"],
  verify:->(*){false},accepted:->(*){false})&&BlueGalarNativeActionTransit.install!,"missing fixture observer")
owner=->{who}
g=BlueGalarHulburyInteriorTravel
visit=g.prepare(cohort:r["cohort"],roles:roles,rows:rows,map_pins:maps,isolated:->{true},
  owner:owner,verify_map:->(m,mid,p){qualified&&m.map_id==mid&&maps[mid]==p},
  permit:->(key,_,_){
    case key
    when :city_to_lobby,:lobby_to_mission then nessa
    when :city_to_table then badge
    when :mission_to_arena then solved
    else true
    end
  },
  arrived:->(k,c,o){arrivals<<[k,c[:at],o[2]];true})
check(visit&&g.publish!(visit),"could not bind the signed gateway")
page=->(key){
  row=rows.fetch(key)
  e=Actor.new(row[:id],row[:map],row[:event_name],0,*row[:cap],[])
  $game_map=Map.new(row[:map],{e.id=>e})
  $game_player.x,$game_player.y,$game_player.direction=[*row[:stand],row[:face]]
  ip=Interpreter.new(e);ip.instance_variable_set(:@list,e.list);$game_system.map_interpreter=ip
}
hop=->(key,truncate=false){
  ip=page.call(key)
  check(g.authorize!(key,ip),"signed transfer refused")
  check(!g.authorize!(key,ip),"duplicate port ticket accepted")
  want=rows[key][:target].dup
  want[1]+=1 if truncate
  $game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction=want
  prev=arrivals.size
  $game_temp.player_transferring=true
  $scene.transfer_player
  if truncate
    check(arrivals.size==prev,"wrong stock destination gave proof")
  else
    check(arrivals.size==prev+1&&arrivals.last==[key,want,88],"expected stock receipt was lost")
  end
}
check(!g.authorize!(:city_to_lobby,page.call(:city_to_lobby)),"pre-Nessa staging opened lobby")
check(!g.authorize!(:city_to_table,page.call(:city_to_table)),"pre-badge staging opened table")
nessa=true
hop.call(:city_to_lobby);hop.call(:lobby_to_mission)
check(!g.authorize!(:mission_to_arena,page.call(:mission_to_arena)),"closed valves skipped")
hop.call(:mission_to_lobby);hop.call(:lobby_to_city)
solved=true
hop.call(:mission_to_arena);hop.call(:arena_to_mission)
badge=true
hop.call(:city_to_table);hop.call(:table_to_city)
hop.call(:city_to_lobby,true)
qualified=false
check(!g.authorize!(:city_to_lobby,page.call(:city_to_lobby)),"wrong signed map accepted")
qualified=true
$PokemonGlobal=Object.new
check(!g.authorize!(:arena_to_mission,page.call(:arena_to_mission)),"other owner inherited travel")
puts "MAPID_GALAR_G03_HULBURY_28_TRAVEL_FIXTURE_OK reciprocal=8 badge=true circuit=true tamper=true native=false"
