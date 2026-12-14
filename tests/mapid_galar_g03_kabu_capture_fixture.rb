require "json"
require "digest"
require_relative "../scripts/regions/GalarFirstGymMissionContacts"
require_relative "../scripts/regions/GalarKabuMissionHost"
module BlueGalarRailEngineEnvelope
  def self.sha256(raw);Digest::SHA256.hexdigest(raw);end
end
def need(v,why);raise why unless v;end
raw=File.binread(File.join(ARGV.fetch(0),"receipt.json"))
r=JSON.parse(raw)["roles"]["kabu_mission"]
need(r["id"].nil?&&!r["normal_encounter_table"]&&r["contacts"].size==3,"wrong detached mission map")
pin=r["after"]; rev=Digest::SHA256.hexdigest(raw)
# This role is only an ephemeral fixture ID, never written to MapInfos.
id=7998
seats=r["contacts"].to_h do |k,v|
  x=v.transform_keys(&:to_sym);x.delete(:sprite_role);x[:species]=x[:species].to_sym
  [k.to_sym,x]
end
lines=seats.sort.map do |key,s|
  [key,s[:id],*s[:action],*s[:stand],s[:face],s[:species],s[:level]].join(",")
end
signature=Digest::SHA256.hexdigest((["galar:kabu:mission:v1",id,pin]+lines).join("\n"))
BlueGalarKabuMissionHost.send(:remove_const,:PINS)
BlueGalarKabuMissionHost.const_set(:PINS,{rev=>signature}.freeze)
$PokemonGlobal=Object.new
$player=Struct.new(:id).new(92)
$game_player=Struct.new(:x,:y,:direction).new
$game_map=Struct.new(:map_id,:events).new(id,{})
$game_system=Struct.new(:map_interpreter).new
$game_temp=Struct.new(:in_battle,:player_transferring).new(false,false)
Event=Struct.new(:id,:map_id,:name,:trigger,:x,:y,:list)
Pokemon=Struct.new(:species,:level)
FakeInterpreter=Struct.new(:e) do
  def get_self;e;end
  def running?;true;end
end
owner=-> {[$PokemonGlobal,$player,$player.id,128]}
gate=false
verdict=:competing_trainer_knockout
seal=Object.new
well_formed=true
replay_wild=nil
last_wild=nil
reset_cases=[]
b=BlueGalarKabuMissionHost.prepare(revision:rev,map_id:id,map_sha:pin,contacts:seats,owner:owner,
  qualified:->(_){gate},attest_map:->(m,n,p){m.equal?($game_map)&&n==id&&p==pin},
  battle:->(spec){
    wild=replay_wild||Pokemon.new(spec[:species],spec[:level])
    last_wild=wild
    spec.slice(:map,:owner,:starter,:actor,:species,:level).merge(request:spec,native_battle:true,
      battle_size:[2,1],partner_id:93,wild_object:wild,wild_object_id:wild.object_id,outcome:verdict,fixture_token:well_formed ? seal : Object.new)
  },
  attest_battle:->(spec,r,who){r[:request].equal?(spec)&&r[:fixture_token].equal?(seal)&&who==owner.call},
  reset_runtime:->(receipt,who){
    ok=who==owner.call&&receipt[:fixture_token].equal?(seal)
    reset_cases<<receipt[:reason] if ok
    ok
  })
need(b&&BlueGalarKabuMissionHost.publish!(b),"exact approved fixture could not bind")
at=->(role) {
  row=seats[role]
  num,xy,st,face=row ? row.values_at(:id,:action,:stand,:face) : BlueGalarKabuMissionHost::EDGE.fetch(role)
  list=[]
  evt=Event.new(num,id,"GALAR_KABU_MISSION_"+role.to_s.upcase,0,*xy,list)
  $game_map.events[num]=evt
  i=FakeInterpreter.new(evt)
  i.instance_variable_set(:@list,list)
  $game_system.map_interpreter=i
  $game_player.x,$game_player.y,$game_player.direction=[*st,face]
  i
}
need(!b.enter!(at.call(:entry)),"entered before verified Nessa/second visit")
gate=true
need(b.enter!(at.call(:entry)),"qualified entry should bind")
need(b.encounter!(:vulpix,at.call(:vulpix))==:retry,"gave player another trainer's KO")
need(!b.finish!(at.call(:finish)),"a rival KO scores nothing")
verdict=:fled
need(b.encounter!(:litwick,at.call(:litwick))==:retry,"gave player flee credit")
verdict=:player_caught;well_formed=false
need(b.encounter!(:sizzlipede,at.call(:sizzlipede))==:retry,"forged capture credited")
well_formed=true
need(b.encounter!(:sizzlipede,at.call(:sizzlipede))==:captured&&b.encounter!(:sizzlipede,at.call(:sizzlipede))==:closed,
     "genuine catch missing or credited twice")
verdict=:player_knockout
need(b.encounter!(:vulpix,at.call(:vulpix))==:player_ko&&!b.finish!(at.call(:finish)),"raised below five points")
verdict=:player_caught
need(b.encounter!(:litwick,at.call(:litwick))==:captured,"genuine Litwick catch missing")
need(b.finish!(at.call(:finish))[:complete]==true,"three actions failed to book five points")
enter_again=->(why){
  $game_map=Struct.new(:map_id,:events).new(7002,{})
  stamp={reason:why,from_map:id,to_map:7002,native_transfer:true,fixture_token:seal}
  need(!b.abandon!(stamp.merge(fixture_token:Object.new))&&b.abandon!(stamp),"real out-of-room reset not authenticated")
  $game_map=Struct.new(:map_id,:events).new(id,{})
  need(b.enter!(at.call(:entry)),"reset did not release the next attempt")
}
enter_again.call(:exit)
verdict=:player_knockout
need(b.encounter!(:litwick,at.call(:litwick))==:player_ko,"first KO failed")
seen=last_wild
need(b.encounter!(:litwick,at.call(:litwick))==:closed,"same patch respawned before another encounter")
need(b.encounter!(:vulpix,at.call(:vulpix))==:player_ko,"second KO failed")
replay_wild=seen
need(b.encounter!(:litwick,at.call(:litwick))==:retry,"old wild object minted a second score")
replay_wild=nil
need(b.encounter!(:litwick,at.call(:litwick))==:player_ko,"different patch did not release Litwick respawn")
need(b.encounter!(:sizzlipede,at.call(:sizzlipede))==:player_ko&&!b.finish!(at.call(:finish)),"four KOs should not pass")
need(b.encounter!(:litwick,at.call(:litwick))==:player_ko,"fifth KO unavailable")
scored=b.finish!(at.call(:finish))[:captures_and_player_knockouts]
need(scored.length==5&&scored.map(&:last)==[1,2,3,4,5]&&scored.all?{|row|row[2]==:player_ko},
  "five separate KOs did not clear the mission")
need(b.encounter!(:vulpix,at.call(:vulpix))==:closed,"battle offered after reaching five points")
enter_again.call(:blackout)
need(reset_cases==[:exit,:blackout]&&!b.finish!(at.call(:finish)),"reset leaked score")
$PokemonGlobal=Object.new
need(!b.finish!(at.call(:finish)),"different owner or profile used previous result")
puts "MAPID_GALAR_G03_KABU_CAPTURE_SCORING_FIXTURE_OK targets=3 points=5 rival_credit=false native=false"
puts "MAPID_GALAR_G03_KABU_FIVE_KOS_OK respawns=true replay_blocked=true off_map_reset=2 native=false"
