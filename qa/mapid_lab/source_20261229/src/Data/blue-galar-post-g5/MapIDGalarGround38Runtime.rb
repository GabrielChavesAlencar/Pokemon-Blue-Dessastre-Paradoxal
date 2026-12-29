# Separate visible_ground actor, never a grass, tree, fishing or water table.
module MapIDGalarGround38Runtime
 extend self
 D=MapIDGalarActorNativeDriver::D
 DATA=MapIDGalarGround38SourceData
 def yes(x,m);raise "Galar Ground38 #{m}" unless x;true;end
 def ready?;@ready==true;end
 def actors;@actors||={};end
 def actor(id);actors[id];end
 def groups;DATA::GROUPS.values.select{|g|$game_map&&g["map_id"]==$game_map.map_id};end
 def group_id(g);DATA::GROUPS.key(g);end
 def base?
  MapIDGalarFirstActorCatalog.base_unchanged?&&MapIDGalarGround20Boot.ready?&&MapIDGalarGround20Runtime.ready?&&MapIDGalarWildAreaClimateRuntime.count_new_tables==376&&MapIDGalarWildAreaClimateRuntime.active_daily_maps.size==16
 end
 def rows(g,w)
  id=group_id(g);key=[id,w];return @verified_rows[key] if @verified_rows&&@verified_rows.key?(key)
  mask=MapIDGalarEncounterPendingData::MASKS.fetch(id)
  yes(mask["method"]=="visible_ground"&&mask["mask_sha256"]==g["mask_sha256"]&&mask["map_id"]==g["map_id"],"exact ground source mask")
  yes(g["track"].all?{|xy|mask["cells"].include?(xy)},"signed track only")
  v=g["source_tables"].select{|r|r["conditions"].include?(w)}
  return [] if v.empty?
  yes(v.map{|r|r["edition"]}.sort==%w[shield sword],"exact both source editions")
  out=v.map do |r|
   t=MapIDGalarCompleteEncounters::TABLES.fetch(r["id"]);p=MapIDGalarCompleteEncounters.reference_rows(r["id"])
   b=MapIDGalarEncounterPendingData::BINDINGS.find{|a|a["mask_id"]==id&&a["table_id"]==r["id"]&&a["condition"].include?(w)}
   yes(b&&t["method"]=="visible_ground"&&t["edition"]==r["edition"]&&t["conditions"].include?(w)&&p.map{|x|[x[0],x[1].to_s]}==r["rows"]&&p.all?{|x|x[2,2]==r["original_level"]}&&p.sum{|x|x[0]}==100,"exact source #{r['id']}")
   [r["edition"],r["id"],p]
  end
  (@verified_rows||={})[key]=out.freeze
 end
 def install!
  return true if ready?
  yes(base?&&DATA::GROUPS.values.sum{|g|g["source_tables"].size}==38,"prior 350/376/Ground20 and 38 separate")
  yes(DATA::PINS.all?{|p,h|MapIDGalarEncounterBridge.validate_file(p,h)}&&DATA::ASSETS.values.all?{|a|MapIDGalarEncounterBridge.validate_file(a["path"],a["sha256"])},"exact body role and seven sprites")
  DATA::GROUPS.each_value{|g|g["source_tables"].flat_map{|x|x["conditions"]}.uniq.each{|w|rows(g,w)}}
  MapIDGalarCompleteNativeAdapter.singleton_class.prepend(Claim)
  Scene_Map.prepend(SceneHook)
  SaveData.singleton_class.prepend(SaveHook)
  @ready=true
 end
 def current_weather;MapIDGalarSelectedEncounterRuntime.actual_weather($game_map.map_id);end
 def context?(g)
  ready?&&g&&$game_map&&g["map_id"]==$game_map.map_id&&MapIDGalarFirstActorCatalog.base_unchanged?&&MapIDGalarGround20Runtime.ready?&&$player&&$player.party.any?{|pk|!pk.egg?}&&MapIDGalarEncounterBridge.region?&&$PokemonGlobal&&$PokemonGlobal.surfing!=true&&MapIDGalarSelectedEncounterRuntime.verify_live?($game_map)&&!rows(g,current_weather).empty?
 end
 def player_xy;[$game_player.x,$game_player.y];end
 def dry?(xy)
  MapIDGalarActorNativeDriver.dry?($game_map,xy)&&player_xy!=xy
 end
 def stance_options(tile,track)
  m=$game_map;D.values.map{|v|[tile[0]+v[0],tile[1]+v[1]]}.reject{|p|track.include?(p)}.select do |p|
   dir=D.key([tile[0]-p[0],tile[1]-p[1]])
   MapIDGalarActorNativeDriver.dry?(m,p)&&m.playerPassable?(*p,dir)&&m.playerPassable?(*tile,10-dir)
  end
 end
 def geometry?(g)
  m=$game_map;path=g["track"]
  path.all?{|xy|dry?(xy)}&&path.each_cons(2).all?{|a,b|dir=D.key([b[0]-a[0],b[1]-a[1]]);dir&&m.playerPassable?(*a,dir)&&m.playerPassable?(*b,10-dir)}&& !stance_options(path.first,path).empty?
 end
 def pick(g,w)
  e,tid,pool=rows(g,w)[rand(2)];roll=rand(100)
  pool.each do |weight,sp,min,max|
   return {identity:sp,edition:e,table_id:tid,weather:w,source_level:min+rand(max-min+1),level:BlueCampaign.wild_level($player.party)} if roll<weight
   roll-=weight
  end
  raise "source weights"
 end
 def spawn!(scene,g)
  id=group_id(g);return false unless context?(g)&&!actors[id]&&!@completed[[id,current_weather]]
  return false unless geometry?(g)&&!$game_map.events.key?(g["eid"])
  set=scene.spriteset($game_map.map_id);return false unless set&&set.map.equal?($game_map)
  c=pick(g,current_weather);a=DATA::ASSETS.fetch(c[:identity].to_s);name=a["path"].sub(/\AGraphics\/Characters\//,"").sub(/\.png\z/,"")
  yes(MapIDGalarEncounterBridge.validate_file(a["path"],a["sha256"]),"exact sprite")
  e=RPG::Event.new(*g["track"].first);e.id=g["eid"];e.name="Galar ground38 actor #{g['map_id']} #{g['eid']}"
  p=e.pages.first;p.trigger=1;p.through=false;p.graphic.character_name=name;p.graphic.direction=2;p.move_speed=3
  p.list=[RPG::EventCommand.new(355,0,["MapIDGalarGround38Runtime.dispatch(self)"]),RPG::EventCommand.new(0,0,[])]
  map=$game_map;event=Game_Event.new(map.map_id,e,map);map.events[e.id]=event
  a={id:id,map:map,event:event,eid:e.id,sprite:nil,choice:c,group:g,token:Object.new,busy:false,pending:false,index:0,step_dir:1,frame:0,motion_steps:0};actors[id]=a
  begin;a[:sprite]=MapIDGalarActorNativeDriver.render!(event);rescue Exception;leave!(id);raise;end
  true
 end
 def motion!(t)
  e=t[:event];return if e.moving?
  t[:frame]+=1;return unless t[:frame]>=24
  src=[e.x,e.y];path=t[:group]["track"]
  return if (player_xy[0]-src[0]).abs+(player_xy[1]-src[1]).abs<=1
  i=path.index(src);yes(i,"actual actor stays on exact signed track")
  d=t[:step_dir];d=-d if i+d<0||i+d>=path.size;dest=path[i+d]
  return unless dry?(dest)
  dir=D.key([dest[0]-src[0],dest[1]-src[1]]);m=t[:map]
  return unless dir&&m.playerPassable?(*src,dir)&&m.playerPassable?(*dest,10-dir)
  e.send(:move_generic,dir,true)
  if [e.x,e.y]==dest;t[:motion_steps]+=1;t[:step_dir]=d;t[:index]=i+d;end
  t[:frame]=0
 end
 def dispatch(interpreter)
  eid=interpreter.instance_variable_get(:@event_id);t=actors.values.find{|x|x[:eid]==eid}
  return false unless t&&!t[:busy]&&!t[:pending]&&context?(t[:group])&&t[:map].equal?($game_map)&&t[:map].events[t[:eid]].equal?(t[:event])&&current_weather==t[:choice][:weather]
  target=[t[:event].x,t[:event].y];off=D[$game_player.direction]
  return false unless off&&[player_xy[0]+off[0],player_xy[1]+off[1]]==target&&t[:group]["track"].include?(target)
  t[:sprite]=MapIDGalarActorNativeDriver.ensure_render!(t[:sprite],t[:event]);return false unless t[:sprite]&&!t[:sprite].disposed?
  t[:busy]=true
  begin
   id=t[:choice][:identity];d=GameData::Species.get(id);pk=Pokemon.new(d.species,BlueCampaign.wild_level($player.party))
   result=MapIDGalarCompleteNativeAdapter.with_ground38_identity(pk,id,t[:map].map_id,t[:token]){WildBattle.start_core(pk)}
   if [1,2,3,4].include?(result);@completed[[t[:id],t[:choice][:weather]]]=true;t[:pending]=true;return true;end
   false
  ensure;t[:busy]=false;end
 end
 def authorized?(id,mid,token)
  t=actors.values.find{|x|x[:token].equal?(token)};t&&t[:busy]&&t[:choice][:identity]==id&&mid==t[:map].map_id&&$game_map.equal?(t[:map])
 end
 module Claim
  def with_ground38_identity(pk,id,mid,token)
   raise "unowned ground38 actor" unless MapIDGalarGround38Runtime.authorized?(id,mid,token)
   assert_native_identity!(pk,id);@generated||=[];claim=[pk.object_id,id.to_sym,mid];@generated<<claim
   begin;yield;ensure;@generated.delete(claim);end
  end
 end
 def leave!(id)
  t=actors[id];return true unless t
  return false if t[:busy]
  MapIDGalarActorNativeDriver.cleanup!(t[:sprite],t[:event]) if t[:sprite]
  t[:map].events.delete(t[:eid]) if t[:map].events[t[:eid]].equal?(t[:event]);actors.delete(id);true
 end
 def leave_all!;actors.keys.each{|id|leave!(id)};end
 def scene_frame!(scene)
  return unless ready?&&$scene.equal?(scene)&&$game_map&&$game_temp&&$player
  return if $game_temp.in_battle||$game_temp.player_transferring||$game_temp.message_window_showing
  key=[$player.id,$game_map.map_id,$game_map.object_id]
  if @visit!=key;leave_all!;@visit=key;@completed={};end
  actors.values.dup.each do |t|
   next if t[:busy]||pbMapInterpreter.running?||t[:event].starting
   leave!(t[:id]) if t[:pending]||!context?(t[:group])||t[:choice][:weather]!=current_weather
  end
  return if pbMapInterpreter.running?||$game_player.moving?||$game_map.events.values.any?{|e|e.starting}
  # Each exact source group has its own signed event/renderer and completion key.
  groups.each do |g|
   id=group_id(g);t=actors[id]
   if t;t[:sprite]=MapIDGalarActorNativeDriver.ensure_render!(t[:sprite],t[:event]);motion!(t)
   else;spawn!(scene,g);end
  end
 rescue StandardError=>e
  Paldea02.note("MAPID_GALAR_GROUND38_HELD #{e.class}: #{e.message}");actors.keys.each{|id|leave!(id) unless actors[id][:busy]}
 end
 def without_actor_for_save
  ts=actors.values.dup
  raise IOError,"Ground38 actor busy" if ts.any?{|t|t[:busy]||(pbMapInterpreter.running?&&pbMapInterpreter.instance_variable_get(:@event_id)==t[:eid])}
  removed=ts.select{|t|t[:map].events[t[:eid]].equal?(t[:event])};removed.each{|t|t[:map].events.delete(t[:eid])}
  begin;yield;ensure
   removed.each do |t|
    if !t[:map].events.key?(t[:eid]);t[:map].events[t[:eid]]=t[:event]
    elsif !t[:map].events[t[:eid]].equal?(t[:event]);leave!(t[:id]);end
   end
  end
 end
 module SceneHook
  def update(*a,&b);r=super;MapIDGalarGround38Runtime.scene_frame!(self);r;end
  def dispose(*a,&b);MapIDGalarGround38Runtime.leave_all! if $game_temp&&$game_temp.title_screen_calling;super;end
 end
 module SaveHook
  def save_to_file(*a,**k,&b);MapIDGalarGround38Runtime.without_actor_for_save{super(*a,**k,&b)};end
 end
end
