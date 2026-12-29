# Inactive 7042 ordinary visible-water method only; exact representative wet actor off established water path.
module MapIDGalarEastLakeVisibleWaterCandidate
 extend self
 MID=7042;AREA=128;EID=29841;TILE=[14,55].freeze;STANCE=[13,55].freeze
 TABLES={"normal"=>{"sword"=>{"id"=>"sword:symbol:013:normal_weather","slots"=>[[55,"WINGULL",0],[25,"FRILLISH",0],[15,"SHELLDER",0],[5,"GOLDEEN",0]],"levels"=>[40,43]},"shield"=>{"id"=>"shield:symbol:013:normal_weather","slots"=>[[55,"WINGULL",0],[25,"FRILLISH",0],[15,"SHELLDER",0],[5,"GOLDEEN",0]],"levels"=>[40,43]}},"overcast"=>{"sword"=>{"id"=>"sword:symbol:013:overcast","slots"=>[[55,"FRILLISH",0],[25,"GOLDEEN",0],[15,"SHELLDER",0],[5,"WINGULL",0]],"levels"=>[40,43]},"shield"=>{"id"=>"shield:symbol:013:overcast","slots"=>[[55,"FRILLISH",0],[25,"GOLDEEN",0],[15,"SHELLDER",0],[5,"WINGULL",0]],"levels"=>[40,43]}},"rain"=>{"sword"=>{"id"=>"sword:symbol:013:raining","slots"=>[[45,"SHELLDER",0],[35,"FRILLISH",0],[15,"GOLDEEN",0],[5,"WINGULL",0]],"levels"=>[40,43]},"shield"=>{"id"=>"shield:symbol:013:raining","slots"=>[[45,"SHELLDER",0],[35,"FRILLISH",0],[15,"GOLDEEN",0],[5,"WINGULL",0]],"levels"=>[40,43]}},"thunderstorm"=>{"sword"=>{"id"=>"sword:symbol:013:thunderstorm","slots"=>[[70,"CHINCHOU",0],[15,"WINGULL",0],[10,"SHELLDER",0],[5,"GOLDEEN",0]],"levels"=>[40,43]},"shield"=>{"id"=>"shield:symbol:013:thunderstorm","slots"=>[[70,"CHINCHOU",0],[15,"WINGULL",0],[10,"SHELLDER",0],[5,"GOLDEEN",0]],"levels"=>[40,43]}},"intense_sun"=>{"sword"=>{"id"=>"sword:symbol:013:intense_sun","slots"=>[[70,"WINGULL",0],[15,"FRILLISH",0],[10,"SHELLDER",0],[5,"GOLDEEN",0]],"levels"=>[40,43]},"shield"=>{"id"=>"shield:symbol:013:intense_sun","slots"=>[[70,"WINGULL",0],[15,"FRILLISH",0],[10,"SHELLDER",0],[5,"GOLDEEN",0]],"levels"=>[40,43]}},"snow"=>{"sword"=>{"id"=>"sword:symbol:013:snowing","slots"=>[[40,"VANILLITE",0],[30,"FRILLISH",0],[20,"SHELLDER",0],[10,"WINGULL",0]],"levels"=>[40,43]},"shield"=>{"id"=>"shield:symbol:013:snowing","slots"=>[[40,"VANILLITE",0],[30,"FRILLISH",0],[20,"SHELLDER",0],[10,"WINGULL",0]],"levels"=>[40,43]}},"snowstorm"=>{"sword"=>{"id"=>"sword:symbol:013:snowstorm","slots"=>[[75,"VANILLITE",0],[15,"GOLDEEN",0],[5,"SHELLDER",0],[5,"WINGULL",0]],"levels"=>[40,43]},"shield"=>{"id"=>"shield:symbol:013:snowstorm","slots"=>[[75,"VANILLITE",0],[15,"GOLDEEN",0],[5,"SHELLDER",0],[5,"WINGULL",0]],"levels"=>[40,43]}},"sandstorm"=>{"sword"=>{"id"=>"sword:symbol:013:sandstorm","slots"=>[[55,"GOLDEEN",0],[30,"SHELLDER",0],[10,"FRILLISH",0],[5,"WINGULL",0]],"levels"=>[40,43]},"shield"=>{"id"=>"shield:symbol:013:sandstorm","slots"=>[[55,"GOLDEEN",0],[30,"SHELLDER",0],[10,"FRILLISH",0],[5,"WINGULL",0]],"levels"=>[40,43]}},"fog"=>{"sword"=>{"id"=>"sword:symbol:013:heavy_fog","slots"=>[[60,"FRILLISH",0],[25,"WINGULL",0],[10,"GOLDEEN",0],[5,"SHELLDER",0]],"levels"=>[40,43]},"shield"=>{"id"=>"shield:symbol:013:heavy_fog","slots"=>[[60,"FRILLISH",0],[25,"WINGULL",0],[10,"GOLDEEN",0],[5,"SHELLDER",0]],"levels"=>[40,43]}}}.freeze
 ASSETS={"GOLDEEN"=>{"path"=>"Graphics/Characters/Followers/GOLDEEN.png","sha256"=>"fb5b7507f680abee79e58ecebde837b8c96ff1cceec48c958f2eb555faa5bb34"},"FRILLISH"=>{"path"=>"Graphics/Characters/Followers/FRILLISH.png","sha256"=>"77821ef56326f5115b349d43d4f49094064ce89085ad93e78c28352c04b9856c"},"SHELLDER"=>{"path"=>"Graphics/Characters/Followers/SHELLDER.png","sha256"=>"4b328dc40e6188439740b8f0b952a07de62c9330184de65709008781ad2e8c10"},"CHINCHOU"=>{"path"=>"Graphics/Characters/Followers/CHINCHOU.png","sha256"=>"5312a050685f3b457e1b6ee6b78f84f32c1a4185889eca195f3223f8a399c6ce"},"WINGULL"=>{"path"=>"Graphics/Characters/Followers/WINGULL.png","sha256"=>"13760a7c2a7cfaa3b07a54661aa00ae4795c8af1d3577602f4289d507a357877"},"VANILLITE"=>{"path"=>"Graphics/Characters/Followers/VANILLITE.png","sha256"=>"93912b27348b4e6741bb3c5f5228d4ca30f8fdc909ecb02fadf1d3b0570b6358"}}.freeze
 PINS={"Data/blue-galar-post-g5/MapIDGalarEastLakePureWater.rb"=>"c2fb598db23bc580f5d74be290128a32cbd2d32f6782c61215fb6abb69ec2868","Data/blue-galar-post-g5/EastLakePureWaterBoot.rb"=>"09c1057da833874ccb9783c3d24742963c5e57dc469f214928d0f9c21df973ca","Data/blue-galar-post-g5/FirstActorOverlayNative.rb"=>"e6e5027f2e5aabb6aa6e1181fb4b867f5924f18c0d0f5adf519c6b4a6a35b9ca","Data/blue-galar-post-g5/FirstActorOverlayRuntime.rb"=>"ea332dc073d7e258409db07cde056815c42d80566f3d44c0896d3f357caeb501","Data/blue-galar-complete-encounters/MapIDGalarCompleteNativeAdapter-CANDIDATE.rb"=>"80b5f841d0df3a9807995026356d5b824f7bb046bcbb432d7c23d44e7c28bf82","Data/blue-galar-post-g5/WildAreaClimateCatalog.rb"=>"4d36ee65524237e6f0f652c05bf9af3514edf9237e7afe19dc407cdabbbaddcb","Data/blue-galar-first-gym/Map7042.rxdata"=>"61bfc4fd62e91aa18ae09eea5310f82f55528ac076f55d7b2395a1c8c0bba3c3","Data/blue-galar-first-gym/Role7042.rxdata"=>"b75ba5698d78067bbca2990564f5486ab42eb6bb43ee448e8cdfd2694818c2d4","Data/Scripts.rxdata"=>"7d0984d7b811adbe872ee022bad09c1d37a234077d5cb1388d6807bfd774b511"}.freeze
 def yes(v,m);raise "East Lake visible-water #{m}" unless v;true;end
 def ready?;@ready==true;end
 def install!
  return true if ready?
  yes(MapIDGalarEastLakePureWaterBoot.ready?&&MapIDGalarEastLakePureWater.ready?&&MapIDGalarEastLakePureWater::CELLS.size==763&&MapIDGalarEncounterBridge.approved_count==350,"actual prior owner and water gate")
  yes(PINS.all?{|p,h|MapIDGalarEncounterBridge.validate_file(p,h)}&&ASSETS.values.all?{|a|MapIDGalarEncounterBridge.validate_file(a["path"],a["sha256"])},"exact native source pins/assets")
  yes(TABLES.size==9&&TABLES.values.all?{|v|v.keys.sort==%w[shield sword]&&v.values.all?{|t|t["slots"].sum{|r|r[0]}==100}},"18 exact separate source tables")
  MapIDGalarCompleteNativeAdapter.singleton_class.prepend(Claim) unless MapIDGalarCompleteNativeAdapter.singleton_class.ancestors.include?(Claim)
  Scene_Map.prepend(SceneHook) unless Scene_Map.ancestors.include?(SceneHook)
  SaveData.singleton_class.prepend(SaveHook) unless SaveData.singleton_class.ancestors.include?(SaveHook)
  @ready=true
 end
 def actor;@actor;end
 def weather
  MapIDGalarSelectedEncounterRuntime.actual_weather(MID)
 end
 def context?
  ready?&&$game_map&&$game_map.map_id==MID&&MapIDGalarEncounterBridge.region?&&$player&&$player.party.any?{|pk|!pk.egg?}&&$PokemonGlobal&&$PokemonGlobal.surfing==true&&MapIDGalarSixthEighthGyms.water_mode?&&MapIDGalarG6Native.water_ride_active?&&MapIDGalarEastLakePureWater.candidate?($game_map,[$game_player.x,$game_player.y])&&MapIDGalarEastLakePureWater.candidate?($game_map,TILE)&&MapIDGalarEastLakePureWater.candidate?($game_map,STANCE)&&TABLES.key?(weather)
 end
 def sample(w)
  options=TABLES.fetch(w);edition=%w[sword shield][rand(2)];t=options.fetch(edition);roll=rand(100)
  t["slots"].each do |weight,identity,form|
   return {edition:edition,table_id:t["id"],identity:identity.to_sym,form:form,weather:w} if roll<weight
   roll-=weight
  end
  raise "invalid original source weights"
 end
 def spawn!(scene)
  return false unless context?&&@actor.nil?&&!@completed[weather]&&[$game_player.x,$game_player.y]!=TILE&&MapIDGalarG6Native.free_event_cell?(TILE)&&MapIDGalarG6Native.free_event_cell?(STANCE)&&!$game_map.events.key?(EID)
  set=scene.spriteset(MID);return false unless set&&set.map.equal?($game_map)
  c=sample(weather);a=ASSETS.fetch(c[:identity].to_s);name=a["path"].sub(/\AGraphics\/Characters\//,"").sub(/\.png\z/,"")
  yes(MapIDGalarEncounterBridge.validate_file(a["path"],a["sha256"]),"exact actual sprite")
  e=RPG::Event.new(*TILE);e.id=EID;e.name="Galar visible water 7042"
  p=e.pages.first;p.trigger=1;p.through=false;p.graphic.character_name=name;p.graphic.direction=2
  p.list=[RPG::EventCommand.new(355,0,["MapIDGalarEastLakeVisibleWaterCandidate.dispatch(self)"]),RPG::EventCommand.new(0,0,[])]
  map=$game_map;event=Game_Event.new(MID,e,map);map.events[EID]=event
  @actor={map:map,event:event,sprite:nil,choice:c,token:Object.new,busy:false,pending:false}
  begin;@actor[:sprite]=MapIDGalarActorNativeDriver.render!(event);rescue Exception;leave!;raise;end
  true
 end
 def dispatch(interpreter)
  t=@actor;return false unless t&&!t[:busy]&&!t[:pending]&&context?&&t[:map].equal?($game_map)&&t[:map].events[EID].equal?(t[:event])&&interpreter.instance_variable_get(:@event_id)==EID&&weather==t[:choice][:weather]
  return false unless [$game_player.x,$game_player.y]==STANCE&&$game_player.direction==6
  t[:sprite]=MapIDGalarActorNativeDriver.ensure_render!(t[:sprite],t[:event]);return false unless t[:sprite]&&!t[:sprite].disposed?
  t[:busy]=true
  begin
   id=t[:choice][:identity];definition=GameData::Species.get(id);pk=Pokemon.new(definition.species,BlueCampaign.wild_level($player.party))
   result=MapIDGalarCompleteNativeAdapter.with_east_lake_water_identity(pk,id,MID,t[:token]){WildBattle.start_core(pk)}
   if [1,2,3,4].include?(result);@completed[t[:choice][:weather]]=true;t[:pending]=true;return true;end
   false
  ensure;t[:busy]=false;end
 end
 def authorized?(id,mid,token)
  t=@actor;t&&t[:busy]&&t[:token].equal?(token)&&t[:choice][:identity]==id&&mid==MID&&$game_map.equal?(t[:map])
 end
 module Claim
  def with_east_lake_water_identity(pk,id,mid,token)
   raise "unowned East Lake water actor" unless MapIDGalarEastLakeVisibleWaterCandidate.authorized?(id,mid,token)
   assert_native_identity!(pk,id);@generated||=[];claim=[pk.object_id,id.to_sym,mid];@generated<<claim
   begin;yield;ensure;@generated.delete(claim);end
  end
 end
 def leave!
  t=@actor;return true unless t
  return false if t[:busy]
  MapIDGalarActorNativeDriver.cleanup!(t[:sprite],t[:event]) if t[:sprite]
  t[:map].events.delete(EID) if t[:map].events[EID].equal?(t[:event]);@actor=nil;true
 end
 def scene_frame!(scene)
  return unless ready?&&$scene.equal?(scene)&&$game_map&&$game_temp&&$player
  return if $game_temp.in_battle||$game_temp.player_transferring||$game_temp.message_window_showing
  key=[$player.id,$game_map.map_id,$game_map.object_id]
  if @visit!=key;leave!;@visit=key;@completed={};end
  t=@actor
  if t&&!t[:busy]&&!pbMapInterpreter.running?&&!t[:event].starting
   leave! if t[:pending]||!context?||t[:choice][:weather]!=weather
  end
  return if pbMapInterpreter.running?||$game_player.moving?||$game_map.events.values.any?{|e|e.starting}
  if @actor;@actor[:sprite]=MapIDGalarActorNativeDriver.ensure_render!(@actor[:sprite],@actor[:event]);return;end
  spawn!(scene)
 rescue StandardError=>e
  Paldea02.note("MAPID_GALAR_EAST_LAKE_VISIBLE_WATER_HELD #{e.class}: #{e.message}");leave! unless @actor&&@actor[:busy]
 end
 def without_actor_for_save
  t=@actor;return yield unless t
  raise IOError,"East Lake actor busy" if t[:busy]||(pbMapInterpreter.running?&&pbMapInterpreter.instance_variable_get(:@event_id)==EID)
  return yield unless t[:map].events[EID].equal?(t[:event])
  t[:map].events.delete(EID)
  begin;yield;ensure
   if !t[:map].events.key?(EID);t[:map].events[EID]=t[:event]
   elsif !t[:map].events[EID].equal?(t[:event]);leave!;end
  end
 end
 module SceneHook
  def update(*a,&b);r=super;MapIDGalarEastLakeVisibleWaterCandidate.scene_frame!(self);r;end
  def dispose(*a,&b);MapIDGalarEastLakeVisibleWaterCandidate.leave! if $game_temp&&$game_temp.title_screen_calling;super;end
 end
 module SaveHook
  def save_to_file(*a,**k,&b);MapIDGalarEastLakeVisibleWaterCandidate.without_actor_for_save{super(*a,**k,&b)};end
 end
end
