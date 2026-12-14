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

require_relative "../scripts/regions/GalarMine2Story"
root=ARGV.fetch(0)
r=JSON.parse(File.binread(File.join(root,"receipt.json")))
src=File.binread(File.join(root,"GalarMine2Travel.rb"))
check(sha(src)==r["script"]&&r.values_at("native","armed")==[false,false],"wrong sealed corridor input")
eval(src,TOPLEVEL_BINDING,"GalarMine2Travel.rb",1)
rows=r["records"].to_h{|k,v|[k.to_sym,v.transform_keys(&:to_sym)]}
pins=r["map_pins"].transform_keys(&:to_i)
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(88)
$game_player=Struct.new(:x,:y,:direction).new
$game_system=Struct.new(:map_interpreter).new
$game_temp=Struct.new(:in_battle,:player_transferring,:player_new_map_id,:player_new_x,:player_new_y,:player_new_direction).new(false,false)
$scene=Scene_Map.new
$map_factory=Object.new
who=[$PokemonGlobal,$player,88,456].freeze
badge=false;hop=false
story=BlueGalarMine2Story.bind(owner:->{who},roles:BlueGalarMine2Story::FIXED.merge(hotel:7102),
  water_badge:->(_){badge},initial_species:->(_){:GROOKEY},verify:->(k,x,_,_){
    if rows.key?(k)
      x[:native_ticket].is_a?(Hash)&&x[:native_ticket][:key]==k
    elsif [:entered,:outskirts,:motostoke].include?(k)
      x[:native_cue][:scope]==:mine2_outskirts&&x[:native_cue][:cohort]==r["cohort"]
    else
      x[:fixture_story_contact]==true
    end
  })
driver=BlueGalarMine2Travel.prepare(revision:r["revision"],cohort:r["cohort"],story:story,owner:->{who},
  post_hop:->(_){hop},verify:->(phase,t,_,row,_,pin){
    mid=phase==:arrival ? row[4][0] : row[0]
    $game_map.map_id==mid&&pins[mid]==pin
  })
check(driver&&BlueGalarMine2Travel.publish!(driver)&&BlueGalarNativeActionTransit.install!,"signed corridor not available")
page=->(key,spoof=false){
  row=rows.fetch(key)
  e=Actor.new(row[:id],row[:map],row[:event_name],0,*row[:cap],[])
  $game_map=Map.new(row[:map],{e.id=>e})
  $game_player.x,$game_player.y,$game_player.direction=[*row[:stand],row[:face]]
  ip=Interpreter.new(spoof ? e.dup : e)
  ip.instance_variable_set(:@list,e.list)
  $game_system.map_interpreter=ip
}
ok=->(key,wrong=false){
  ip=page.call(key)
  check(BlueGalarMine2Travel.authorize!(key,ip),"expected allowed Action: #{key}")
  check(!BlueGalarMine2Travel.authorize!(key,ip),"Action replay accepted")
  target=rows[key][:target].dup
  target[1]+=1 if wrong
  $game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction=target
  $game_temp.player_transferring=true
  $scene.transfer_player
}
no=->(key,spoof=false){check(!BlueGalarMine2Travel.authorize!(key,page.call(key,spoof)),"unexpected Action: #{key}")}
no.call(:hulbury_to_mine)
badge=true
no.call(:hulbury_to_mine)
hop=true
no.call(:hulbury_to_mine,true)
ip=page.call(:hulbury_to_mine)
$game_player.direction=4
check(!BlueGalarMine2Travel.authorize!(:hulbury_to_mine,ip),"unfaced Action")
ok.call(:hulbury_to_mine,true)
check(story.next_event==:entered,"wrong stock landing granted chapter")
ok.call(:hulbury_to_mine)
check(story.next_event==:bede,"genuine fixture landing did not advance")
ok.call(:mine_to_hulbury);ok.call(:hulbury_to_mine)
check(story.next_event==:bede,"return or reentry gave chapter credit")
no.call(:mine_to_outskirts)
fixture=->(key,more){
  $game_map=Map.new(7027,{})
  base={map:7027,owner:88,starter:456,fixture_story_contact:true}
  check(story.observe(key,base.merge(more)),"invalid ledger test setup: #{key}")
}
fixture.call(:bede,{kind: :real_trainer_win,opponent: :mine2_bede,roster:BlueGalarMine2Story::BEDE,result:1,real_battle:true})
no.call(:mine_to_outskirts)
fixture.call(:yell,{kind: :real_double_win,opponents:[:mine2_yell_a,:mine2_yell_b],foes:BlueGalarMine2Story::YELL,
  result:1,ally: :hop,battle_size:[2,2],ally_slots_distinct:true,ally_party_owner:99,player_initial_species: :GROOKEY,ally_party:[[:WOOLOO,22],[:CORVISQUIRE,21],[:DRIZZILE,24]],ally_species:[:WOOLOO,:CORVISQUIRE,:DRIZZILE]})
no.call(:mine_to_outskirts)
fixture.call(:kabu,{kind: :completed_scene,speaker: :kabu,contact: :mine2_south_training,completed:true})
ok.call(:mine_to_outskirts)
check(story.next_event==:motostoke,"Outskirts arrival ledger missing")
ok.call(:outskirts_to_mine);ok.call(:mine_to_outskirts);ok.call(:outskirts_to_motostoke);ok.call(:motostoke_to_outskirts)
check(story.next_event==:marnie,"Motostoke arrival/replay advanced incorrectly")
$PokemonGlobal=Object.new
no.call(:hulbury_to_mine)
puts "MAPID_GALAR_G04_MINE2_TRAVEL_FIXTURE_OK reciprocal=6 post_hop=true pre_battle_blocked=true replay_safe=true native=false"
