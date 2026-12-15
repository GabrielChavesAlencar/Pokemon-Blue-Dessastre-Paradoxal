require "json"
require_relative "../../scripts/regions/GalarPostgameStory"
require_relative "../../scripts/regions/GalarPlantPostgame"
m=BlueGalarPostgameStory
mod=BlueGalarPlantPostgame
r=JSON.parse(File.binread(ARGV.fetch(0)))
def ck(b);raise "G07 plant postgame detached proof mismatch" unless b;end
ck(!r["native"]&&!r["installer"]&&r["map_id"].nil?&&r["authorized_live_transfers"]==0&&
   r["events_preserved"]==[7653,7682]&&r.values_at("event","at","stand","face")==
     [mod::ID,mod::AT,mod::STAND.first(2),mod::STAND.last]&&r["event_name"]==mod::NAME)
P=Struct.new(:id)
M=Struct.new(:map_id,:events)
Avatar=Struct.new(:x,:y,:direction)
Actor=Struct.new(:id,:map_id,:name,:x,:y,:trigger,:list)
Temp=Struct.new(:in_battle,:player_transferring)
System=Struct.new(:map_interpreter)
class Scene
  def initialize(actor);@actor=actor;@list=actor.list;end
  def get_self;@actor;end
  def running?;true;end
end
[:sword,:shield].each do |edition|
  $PokemonGlobal=Object.new;$player=P.new(12);$game_player=Avatar.new(*mod::STAND)
  $game_temp=Temp.new(false,false)
  $game_map=M.new(7022,{})
  actor=Actor.new(mod::ID,m::PLANT,mod::NAME,*mod::AT,0,[])
  interpreter=Scene.new(actor)
  $game_system=System.new(interpreter)
  owned=-> {[$PokemonGlobal,$player,12,122]}
  token=Object.new
  signed=->(k,r,_,_site){r[:witness].equal?(token)}
  spec={map_id:7090,digest:r["output"],anchor:[22,20]} # synthetic only
  story=m.bind(owner:owned,edition:edition,champion:->(_g){true},summit:spec,witness:signed,owns:->(*){false})
  prepare=->(**ex){{owner:12,starter:122,map_id:$game_map.map_id,result:1,witness:token}.merge(ex)}
  legal=r["actor_policy"].fetch(edition.to_s).to_sym
  wrong=legal==:shielbert_plant ? :sordward_plant : :shielbert_plant
  ck(!mod.publish!(cohort: :unapproved,digest:r["output"],story:story,isolated:-> {true},
        verify_map:->(*){true},driver:->(*) {raise "unapproved publication" })&&!mod.offer(interpreter))
  mode=:valid
  verifier=->(map,digest){map.equal?($game_map)&&digest==r["output"]}
  attempts=0
  drive=->(role,i) do
    attempts+=1
    ck(role==legal&&i.equal?(interpreter))
    prepare.call(role:(mode==:wrong ? wrong : legal),native_trainer_battle:mode!=:fake,result:(mode==:loss ? 2 : 1))
  end
  contact=mod.const_get(:Contact).new(r["output"],story,-> {true},verifier,drive)
  ck(!contact.offer(interpreter)&&attempts==0)
  ck(story.event(:weald_hop,prepare.call(role: :weald_hop,native_trainer_battle:true)))
  weald=edition==:sword ? :sordward_weald : :shielbert_weald
  ck(story.event(:weald_brother,prepare.call(role:weald,native_trainer_battle:true)))
  m::FIRST.each{|gym,sp|ck(story.event(:first_stadium,prepare.call(stadium:gym,species:sp,native_dynamax_outbreak:true)))}
  $game_map.map_id=m::LAB
  ck(story.event(:lab_pair,prepare.call(role: :wedgehurst_two_brothers,native_trainer_battle:true,hop_is_native_ally:true)))
  m::SECOND_SHARED.merge(m::SECOND_VARIANT.fetch(edition)).each do |gym,sp|
    ck(story.event(:second_stadium,prepare.call(stadium:gym,species:sp,native_dynamax_outbreak:true)))
  end
  $game_map.map_id=m::PLANT
  $game_map.events[mod::ID]=actor
  ck(!contact.offer(interpreter)&&attempts==0)
  ck(story.event(:ballonlea_bede,prepare.call(role: :ballonlea_postgame_bede,native_trainer_battle:true)))
  ck(story.plant_brother_role==legal)
  $game_player.direction=2
  ck(!contact.offer(interpreter)&&attempts==0)
  $game_player.direction=8
  ck(!contact.offer(Scene.new(actor))&&attempts==0)
  $game_temp.player_transferring=true
  ck(!contact.offer(interpreter)&&attempts==0)
  $game_temp.player_transferring=false
  [:wrong,:fake,:loss].each{|x|mode=x;ck(!contact.offer(interpreter)&&story.plant_brother_role==legal)}
  mode=:valid
  ck(contact.offer(interpreter)&&story.plant_brother_role.nil?&&!contact.offer(interpreter)&&attempts==4)
end
puts "MAPID_GALAR_G07_PLANT_POSTGAME_EDITION_SCENE_SOURCE_OK editions=2 rejects_wrong_side_and_repeat=true native=false"
