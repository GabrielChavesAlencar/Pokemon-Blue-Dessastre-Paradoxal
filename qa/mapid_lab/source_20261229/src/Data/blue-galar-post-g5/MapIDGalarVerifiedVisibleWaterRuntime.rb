# Inactive reusable visible water actor template. No movement/collider/terrain/gate changes.
# Native source data and receipt export must be generated/pinned before any execution.
module MapIDGalarVerifiedVisibleWaterRuntime
  extend self
  MAPS=[7043,7045,7047,7048,7049,7054].freeze
  CURRENT_WATER_BIKE_ONLY=[7043,7045,7047,7054].freeze
  D={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  def yes(v,m); raise "Galar verified visible water #{m}" unless v; true; end
  def configured?; !!@data; end
  def actor; @actor; end
  def map_id; $game_map&&$game_map.map_id; end
  def weather; MapIDGalarSelectedEncounterRuntime.actual_weather(map_id); end
  # Explicit QA-only mount in exact disposable clone. It never authorizes new map movement.
  def configure_source_qa!(data,selected)
    yes(ENV['G6_VERIFIED_WATER_SOURCE_QA']=='1'&&File.basename(File.dirname(File.realpath('.')))=='QA'&&File.basename(File.dirname(File.dirname(File.realpath('.'))))=='CloudEntrega','explicit native source QA only')
    yes((selected-CURRENT_WATER_BIKE_ONLY).empty?,'7048/7049 held until independent actual movement gate release')
    configure!(data,selected)
  end
  # Production entry point requires exact independently exported both-variant native receipt registry.
  # Does not reuse source-only QA fixture or accept a boolean claiming source proof.
  def configure_production!(data,selected,approved)
    yes(!ENV['G6_VERIFIED_WATER_SOURCE_QA'],'production scope distinct from source QA')
    yes(selected.sort==approved.keys.map(&:to_i).sort&&(selected-CURRENT_WATER_BIKE_ONLY).empty?,'scope only currently reviewed native gate maps; future gate extension separate')
    selected.each do |mid|
      g=data.fetch('maps').fetch(mid.to_s);rows=approved.fetch(mid.to_s)
      expected=g.fetch('components').keys.product(g.fetch('tables').keys)
      yes(rows.keys.sort==%w[shield sword],'both campaign native receipts')
      rows.each_value do |r|
        yes(r.fetch('approved_after_native_qa')==true&&r.fetch('same_player')==true&&r.fetch('map_id')==mid&&r.fetch('mask_sha256')==g.fetch('mask_sha256'),'exact native source/geometry receipt')
        yes(%w[result_sha256 proof_sha256 qa_log_sha256].all?{|k|r.fetch(k).match?(/\A[0-9a-f]{64}\z/)},'archived native proof pins')
        contexts=r.fetch('contexts')
        yes(contexts.map{|x|[x.fetch('component'),x.fetch('weather')]}.sort==expected.sort,'all source climates and all wet components (no group conflation)')
        primary=g.fetch('components').keys.sort.first
        expected_battles=18+2*(g.fetch('components').size-1)
        yes(r.fetch('primary_component')==primary&&r.fetch('native_selections')==18*g.fetch('components').size&&r.fetch('native_battles')==expected_battles&&r.fetch('selection_only')==18*g.fetch('components').size-expected_battles,'exact independent map/extra component evidence coverage')
        contexts.each do |x|
          cid=x.fetch('component');w=x.fetch('weather')
          component=g.fetch('components').fetch(cid);tables=g.fetch('tables').fetch(w)
          yes(x.fetch('actual_water_bike')==true&&x.fetch('actual_native_access')==true&&x.fetch('actual_safe_return')==true&&x.fetch('actor')==component.fetch('actor')&&x.fetch('stance')==component.fetch('stance'),'native route/actor/return witness')
          battles=x.fetch('edition_battles');yes(battles.keys.sort==%w[shield sword],'same save both source editions')
          take=cid==primary||w=='normal'
          battles.each do |ed,b|
            yes(b.fetch('table_id')==tables.fetch(ed).fetch('id')&&tables.fetch(ed).fetch('slots').any?{|_,sp,form|sp==b.fetch('identity')&&form==b.fetch('form')}&&%w[native_event native_selection native_renderer native_cleanup].all?{|k|b.fetch(k)==true},'actual native source selection and renderer')
            yes(b.fetch('native_contact')==take&&b.fetch('native_battle')==take,'never label a selection as a battle')
            yes(take ? [1,4].include?(b.fetch('outcome')) : b.fetch('outcome').nil?,'real native decision only for battle')
          end
        end
      end
    end
    configure!(data,selected)
  end
  def configure!(data,selected)
    yes(!configured?&&!selected.empty?&&(selected-MAPS).empty?,'explicit new isolated registry')
    yes(MapIDGalarEncounterBridge.approved_count==350&&MapIDGalarCompleteEncounters.bound_count==350,'prior hidden/rod owner untouched')
    yes(data.fetch('source_table_count')==108&&data.fetch('native_pins').all?{|p,h|MapIDGalarEncounterBridge.validate_file(p,h)}&&data.fetch('assets').values.all?{|a|MapIDGalarEncounterBridge.validate_file(a.fetch('path'),a.fetch('sha256'))},'exact reviewed source and local native dependencies')
    @data=data;@selected=selected.freeze;@components={};@verified={};@raw={}
    selected.each do |mid|
      g=data.fetch('maps').fetch(mid.to_s);yes(g.fetch('currently_native_bike_whitelist')==true,'native gate must independently exist, not add here')
      @components[mid]=g.fetch('components').transform_values{|p|p.fetch('component_cells').to_h{|xy|[xy,true]}}
      yes(g.fetch('tables').size==9&&g.fetch('tables').values.all?{|w|w.keys.sort==%w[shield sword]&&w.values.all?{|t|t.fetch('slots').sum{|x|x[0]}==100}},'complete exact weighted original climates')
    end
    Scene_Map.prepend(SceneHook) unless Scene_Map.ancestors.include?(SceneHook)
    SaveData.singleton_class.prepend(SaveHook) unless SaveData.singleton_class.ancestors.include?(SaveHook)
    MapIDGalarCompleteNativeAdapter.singleton_class.prepend(Claim) unless MapIDGalarCompleteNativeAdapter.singleton_class.ancestors.include?(Claim)
    PokemonEncounters.prepend(RandomWaterHold) unless PokemonEncounters.ancestors.include?(RandomWaterHold)
    true
  end
  def group; @data.fetch('maps').fetch(map_id.to_s); end
  def verify_live?(m)
    raw,role=@raw[m.map_id]||=begin
      g=@data.fetch('maps').fetch(m.map_id.to_s);body=Marshal.load(File.binread(g.fetch('native_map_path')));roles=Marshal.load(File.binread(g.fetch('native_role_path')))
      yes(body.tileset_id==1&&roles.length==2&&roles[1].is_a?(RPG::Tileset),"exact local serialized role slot; global role id remains manifest pin")
      [body,roles[body.tileset_id]]
    end
    actual=m.instance_variable_get(:@map);return false unless raw.is_a?(RPG::Map)&&role.is_a?(RPG::Tileset)&&actual
    key=[m.object_id,actual.object_id,MapIDGalarSixthEighthGyms.water_mode? == true];return @verified[m.map_id][1] if @verified[m.map_id]&&@verified[m.map_id][0]==key
    eq=MapIDGalarSelectedEncounterRuntime
    ok=[m.width,m.height]==[raw.width,raw.height]&&eq.same_table?(actual.data,raw.data,[raw.width,raw.height,3])&&m.instance_variable_get(:@tileset_name)==role.tileset_name&&%i[passages priorities terrain_tags].all?{|k|s=role.public_send(k);v=m.instance_variable_get(:"@#{k}");s&&v&&eq.same_table?(v,s,[s.xsize])}
    @verified[m.map_id]=[key,ok];ok
  end
  def component(xy)
    return nil unless configured?&&@selected.include?(map_id)&&@components[map_id]
    ids=@components[map_id].select{|_,cells|cells.key?(xy)}.keys
    ids.size==1 ? ids.first : nil
  end
  def actual_wet?(xy)
    $game_map&&$game_map.valid?(*xy)&&MapIDGalarG6Native.water?(map_id,xy)&&$game_map.terrain_tag(*xy).id_number==99&&MapIDGalarSixthEighthGyms.ride_water?(map_id,xy)
  end
  def weather_gate?(mid)
    # Existing actual daily-calendar map scope; no newly enabled climate from an encounter module.
    MapIDGalarActiveDailyWeatherGate.active_daily_maps.include?(mid)
  end
  def context?
    return false unless configured?&&@selected.include?(map_id)&&MapIDGalarEncounterBridge.region?&&$player&&$player.party.any?{|pk|!pk.egg?}&&$PokemonGlobal&&$PokemonGlobal.surfing==true&&MapIDGalarSixthEighthGyms.water_mode?&&MapIDGalarG6Native.water_ride_active?
    id=component([$game_player.x,$game_player.y]);return false unless id&&verify_live?($game_map)&&actual_wet?([$game_player.x,$game_player.y])&&group.fetch('tables').key?(weather)&&weather_gate?(map_id)
    id
  end
  # Only suppress ordinary legacy random Water generation on exact proven managed water, never fishing or dry Land.
  module RandomWaterHold
    def has_encounter_type?(type); return false if type==:Water&&MapIDGalarVerifiedVisibleWaterRuntime.context?;super;end
    def choose_wild_pokemon(type,*a); return nil if type==:Water&&MapIDGalarVerifiedVisibleWaterRuntime.context?;super;end
    def encounter_triggered?(type,*a); return false if type==:Water&&MapIDGalarVerifiedVisibleWaterRuntime.context?;super;end
  end
  def choose(w)
    e=%w[sword shield][rand(2)];t=group.fetch('tables').fetch(w).fetch(e);roll=rand(100)
    t.fetch('slots').each do |weight,identity,form|
      return {edition:e,table_id:t.fetch('id'),identity:identity.to_sym,form:form,weather:w} if roll<weight
      roll-=weight
    end
    raise 'invalid original source weights'
  end
  def spawn!(scene,id)
    p=group.fetch('components').fetch(id);tile=p.fetch('actor');stance=p.fetch('stance');eid=29850+MAPS.index(map_id)
    return false if @actor||@completed[[id,weather]]||[$game_player.x,$game_player.y]==tile||$game_map.events.key?(eid)
    return false unless actual_wet?(tile)&&actual_wet?(stance)&&MapIDGalarG6Native.free_event_cell?(tile)&&MapIDGalarG6Native.free_event_cell?(stance)
    set=scene.spriteset(map_id);return false unless set&&set.map.equal?($game_map)
    c=choose(weather);a=@data.fetch('assets').fetch(c[:identity].to_s);name=a.fetch('path').sub(/\AGraphics\/Characters\//,'').sub(/\.png\z/,'')
    yes(MapIDGalarEncounterBridge.validate_file(a.fetch('path'),a.fetch('sha256')),'exact native sprite')
    e=RPG::Event.new(*tile);e.id=eid;e.name='Galar ordinary visible water actor'
    page=e.pages.first;page.trigger=1;page.through=false;page.graphic.character_name=name;page.graphic.direction=2
    page.list=[RPG::EventCommand.new(355,0,['MapIDGalarVerifiedVisibleWaterRuntime.dispatch(self)']),RPG::EventCommand.new(0,0,[])]
    map=$game_map;event=Game_Event.new(map_id,e,map);map.events[eid]=event
    @actor={map:map,event:event,eid:eid,component:id,site:p,choice:c,token:Object.new,busy:false,pending:false,sprite:nil}
    begin;@actor[:sprite]=MapIDGalarActorNativeDriver.render!(event);rescue Exception;leave!;raise;end
    true
  end
  def dispatch(interpreter)
    t=@actor;return false unless t&&!t[:busy]&&!t[:pending]&&context? == t[:component]&&t[:map].equal?($game_map)&&t[:map].events[t[:eid]].equal?(t[:event])&&interpreter.instance_variable_get(:@event_id)==t[:eid]&&weather==t[:choice][:weather]
    tile=t[:site].fetch('actor');stance=t[:site].fetch('stance');dir=D.key([tile[0]-stance[0],tile[1]-stance[1]])
    return false unless [$game_player.x,$game_player.y]==stance&&$game_player.direction==dir
    t[:sprite]=MapIDGalarActorNativeDriver.ensure_render!(t[:sprite],t[:event]);return false unless t[:sprite]&&!t[:sprite].disposed?
    t[:busy]=true
    begin
      id=t[:choice][:identity];d=GameData::Species.get(id);pk=Pokemon.new(d.species,BlueCampaign.wild_level($player.party))
      outcome=MapIDGalarCompleteNativeAdapter.with_verified_water_identity(pk,id,map_id,t[:token]){WildBattle.start_core(pk)}
      @last_result=outcome
      if [1,2,3,4].include?(outcome);@completed[[t[:component],t[:choice][:weather]]]=true;t[:pending]=true;return true;end
      false
    ensure;t[:busy]=false;end
  end
  def authorized?(id,mid,token);t=@actor;t&&t[:busy]&&t[:token].equal?(token)&&t[:choice][:identity]==id&&t[:map].map_id==mid&&$game_map.equal?(t[:map]);end
  module Claim
    def with_verified_water_identity(pk,id,mid,token)
      raise 'unowned verified water actor' unless MapIDGalarVerifiedVisibleWaterRuntime.authorized?(id,mid,token)
      assert_native_identity!(pk,id);@generated||=[];claim=[pk.object_id,id.to_sym,mid];@generated<<claim
      begin;yield;ensure;@generated.delete(claim);end
    end
  end
  def leave!
    t=@actor;return true unless t;return false if t[:busy]
    MapIDGalarActorNativeDriver.cleanup!(t[:sprite],t[:event]) if t[:sprite]
    t[:map].events.delete(t[:eid]) if t[:map].events[t[:eid]].equal?(t[:event]);@actor=nil;true
  end
  def frame!(scene)
    return unless configured?&&$scene.equal?(scene)&&$game_map&&$game_temp&&$player
    return if $game_temp.in_battle||$game_temp.player_transferring||$game_temp.message_window_showing
    key=[$player.id,map_id,$game_map.object_id]
    if @visit!=key;leave!;@visit=key;@completed={};end
    id=context?;t=@actor
    if t&&!t[:busy]&&!pbMapInterpreter.running?&&!t[:event].starting
      leave! if t[:pending]||id!=t[:component]||t[:choice][:weather]!=weather
    end
    return if pbMapInterpreter.running?||$game_player.moving?||$game_map.events.values.any?{|e|e.starting}
    if @actor;@actor[:sprite]=MapIDGalarActorNativeDriver.ensure_render!(@actor[:sprite],@actor[:event]);return;end
    spawn!(scene,id) if id
  rescue StandardError=>e
    Paldea02.note("MAPID_GALAR_VERIFIED_WATER_VISIT_HELD #{e.class}: #{e.message}");leave! unless @actor&&@actor[:busy]
  end
  def without_actor_for_save
    t=@actor;return yield unless t
    raise IOError,'visible water actor busy' if t[:busy]||(pbMapInterpreter.running?&&pbMapInterpreter.instance_variable_get(:@event_id)==t[:eid])
    return yield unless t[:map].events[t[:eid]].equal?(t[:event])
    t[:map].events.delete(t[:eid]);begin;yield;ensure
      if !t[:map].events.key?(t[:eid]);t[:map].events[t[:eid]]=t[:event]
      elsif !t[:map].events[t[:eid]].equal?(t[:event]);leave!;end
    end
  end
  module SceneHook
    def update(*a,&b);r=super;MapIDGalarVerifiedVisibleWaterRuntime.frame!(self);r;end
    def dispose(*a,&b);MapIDGalarVerifiedVisibleWaterRuntime.leave! if $game_temp&&$game_temp.title_screen_calling;super;end
  end
  module SaveHook
    def save_to_file(*a,**k,&b);MapIDGalarVerifiedVisibleWaterRuntime.without_actor_for_save{super(*a,**k,&b)};end
  end
end
