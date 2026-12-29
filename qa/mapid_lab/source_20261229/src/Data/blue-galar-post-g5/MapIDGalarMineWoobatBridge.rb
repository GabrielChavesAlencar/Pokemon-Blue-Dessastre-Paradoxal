# Native scoped fixed bridge Woobat. Never register a random cave/grass pool.
module MapIDGalarMineWoobatBridgeCandidate
  extend self
  MAP=7026;SOURCE="pkhex-static-74".freeze;SOURCE_LEVEL=16
  ABOVE=[35,12].freeze;STANCE=[35,13].freeze;PATH=[[35,12],[36,12],[36,13],[35,13],[35,12]].freeze
  BELOW=[[29,13],[30,13]].freeze
  EIDS=[32126,32127,32128].freeze
  MAP_PATH="Data/blue-galar-first-gym/Map7026.rxdata".freeze;MAP_SHA="548b93d3462da750451828938beea2e184eb5252bcd103acd165e3adb9de06f8".freeze
  ROLE_PATH="Data/blue-galar-first-gym/Role7026.rxdata".freeze;ROLE_SHA="86e8061bc7839dcd19dddeea1febe97a146f31997dbd6669e13d14bd0269969a".freeze
  SPRITE_NAME="Followers/WOOBAT".freeze;SPRITE_SHA="4be4698db86249339bb14ce60ee87375dc9ead473eccd2492c5c3ba812ac3b37".freeze
  def yes(x,m);raise "Mine1 Woobat native #{m}" unless x;true;end
  def installed?; @armed==true; end
  def allowed?(layer,id,visit_completed)
    layer==:above_bridge&&id==SOURCE&&visit_completed!=true
  end
  def install!
    return true if installed?
    yes(!@armed&&MapIDGalarFirstActorOverlayRuntime.configured?&&MapIDGalarFirstActorCatalog.base_unchanged?,"existing lifecycle and 350 unchanged")
    yes(MapIDGalarEncounterBridge.validate_file(MAP_PATH,MAP_SHA)&&MapIDGalarEncounterBridge.validate_file(ROLE_PATH,ROLE_SHA)&&MapIDGalarEncounterBridge.validate_file("Graphics/Characters/#{SPRITE_NAME}.png",SPRITE_SHA),"exact source bridge/body/role/sprite")
    yes(defined?(MapIDGalarDryVisibleBatch04Runtime)&&MapIDGalarDryVisibleBatch04Runtime.configured?&&MapIDGalarDryVisibleBatch04Runtime.source_tables_count==6,"existing native cave visible tables unchanged")
    MapIDGalarFirstActorOverlayRuntime.singleton_class.prepend(Lifecycle);@armed=true
  end
  def native_scope!
    yes(@armed&&$game_map&&$game_map.map_id==MAP&&MapIDGalarEncounterBridge.region?&&$player&&$player.party.any?{|p|!p.egg?},"native Mine1 region/map/party")
    # Mine1 body not part of legacy selected random owner; use independently
    # signed cave driver from Batch04, rather than claiming hidden grass ownership.
    MapIDGalarDryVisibleBatch04Catalog.context!("7026:30:visible_land")
    yes(MapIDGalarDryVisibleBatch04Catalog.verify_live?("7026:30:visible_land",$game_map),"verified independent cave context")
  end
  module BelowVisual
    attr_accessor :galar_woobat_below
    def update(*a,&b)
      r=super
      if galar_woobat_below&&respond_to?(:y=);self.y+=4;end
      r
    end
  end
  def event_for(tile,eid,below)
    map=$game_map;yes(!map.events.key?(eid)&&!map.events.values.any?{|e|[e.x,e.y]==tile},"no existing actor overwrite")
    e=RPG::Event.new(*tile);e.id=eid;e.name=below ? "Mine1 Woobat lower visual" : "Mine1 Woobat above bridge"
    page=e.pages.first;page.through=below;page.trigger=below ? 0 : 1;page.graphic.character_name=SPRITE_NAME;page.graphic.direction=2
    page.list=below ? [RPG::EventCommand.new(0,0,[])] : [RPG::EventCommand.new(355,0,["MapIDGalarMineWoobatBridgeCandidate.dispatch(self)"]),RPG::EventCommand.new(0,0,[])]
    event=Game_Event.new(map.map_id,e,map);map.events[eid]=event
    begin
      sprite=MapIDGalarActorNativeDriver.render!(event)
      if below;sprite.singleton_class.prepend(BelowVisual);sprite.galar_woobat_below=true;sprite.update;end
      {event:event,sprite:sprite,eid:eid,map:map,layer:below ? :below_bridge : :above_bridge,token:Object.new,busy:false}
    rescue Exception
      map.events.delete(eid) if map.events[eid].equal?(event);raise
    end
  end
  def spawn!
    native_scope!;return false if @records||@done
    map=$game_map;dir=8
    yes(MapIDGalarActorNativeDriver.dry?(map,STANCE)&&MapIDGalarActorNativeDriver.dry?(map,ABOVE)&&map.playerPassable?(*STANCE,dir)&&map.playerPassable?(*ABOVE,2),"actual native bridge deck/stance")
    yes(PATH.all?{|xy|MapIDGalarActorNativeDriver.dry?(map,xy)},"actual native deck dry path")
    BELOW.each{|xy|yes(map.valid?(*xy)&&[2,4,6,8].none?{|d|map.playerPassable?(*xy,d)},"actual blocked trench visual only")}
    @records=[]
    begin
      @records<<event_for(ABOVE,EIDS[0],false)
      BELOW.each_with_index{|xy,i|@records<<event_for(xy,EIDS[i+1],true)}
      yes(@records.count{|t|t[:layer]==:above_bridge}==1&&@records.count{|t|t[:layer]==:below_bridge}==2,"one encounter actor and two lower decorative")
      true
    rescue Exception
      cleanup!;raise
    end
  end
  def above;Array(@records).find{|t|t[:layer]==:above_bridge};end
  def authorized?(id,mid,token)
    t=above;!!(@armed&&t&&t[:busy]&&id==:WOOBAT&&mid==MAP&&t[:token].equal?(token)&&t[:map].equal?($game_map)&&allowed?(t[:layer],SOURCE,@done))
  end
  def dispatch(interpreter)
    native_scope!;t=above;return false unless t&&!t[:busy]&&allowed?(t[:layer],SOURCE,@done)
    return false unless t[:map].events[t[:eid]].equal?(t[:event])&&interpreter.instance_variable_get(:@event_id)==t[:eid]&&[$game_player.x,$game_player.y]==STANCE&&$game_player.direction==8
    t[:sprite]=MapIDGalarActorNativeDriver.ensure_render!(t[:sprite],t[:event]);yes(t[:sprite]&&!t[:sprite].disposed?,"actual native above renderer")
    level=BlueCampaign.wild_level($player.party);yes(level.is_a?(Integer)&&level.between?(1,100),"45% native player level")
    t[:busy]=true
    begin
      pk=Pokemon.new(:WOOBAT,level)
      result=MapIDGalarCompleteNativeAdapter.with_actor_identity(pk,:WOOBAT,MAP,t[:token]){WildBattle.start_core(pk)}
      yes([1,2,3,4].include?(result),"actual fixed native battle")
      @done=true;@pending=true;true
    ensure
      t[:busy]=false
    end
  end
  def erase_one!(t)
    yes(!t[:busy],"no actor battle removal")
    e=t[:map].events[t[:eid]]
    if e.equal?(t[:event]);e.erase;t[:map].events.delete(t[:eid]);end
    MapIDGalarActorNativeDriver.cleanup!(t[:sprite],t[:event])
  end
  def clear_visit!;cleanup!;@done=false;@visit_key=nil;end
  def cleanup!
    Array(@records).each{|t|erase_one!(t)};@records=nil;@pending=false;true
  end
  # Production uses actual scene entry/idle, never a QA spawn call.
  def frame!(scene)
    return unless @armed&&$scene.equal?(scene)&&$game_map&&$game_temp&&$player&&$game_player
    return if $game_temp.in_battle||$game_temp.player_transferring||$game_temp.message_window_showing
    key=[$player.id,$game_map.map_id]
    if @visit_key!=key
      cleanup!;@done=false;@visit_key=key
    elsif @records&&@records.any?{|t|!t[:map].equal?($game_map)}
      cleanup! # same-map reload does not reset one-per-visit completed flag
    end
    return unless $game_map.map_id==MAP&&MapIDGalarEncounterBridge.region?&&$player.party.any?{|p|!p.egg?}
    return if pbMapInterpreter.running?||$game_map.events.values.any?{|e|e.starting}||$game_player.moving?
    if @pending
      t=above;erase_one!(t) if t;@records.delete(t);@pending=false
    end
    set=scene.spriteset(MAP);return unless set&&set.map.equal?($game_map)
    if @records
      @records.each do |t|
        t[:sprite]=MapIDGalarActorNativeDriver.ensure_render!(t[:sprite],t[:event])
        if t[:layer]==:below_bridge&&t[:sprite]&&!t[:sprite].respond_to?(:galar_woobat_below)
          t[:sprite].singleton_class.prepend(BelowVisual);t[:sprite].galar_woobat_below=true;t[:sprite].update
        end
      end
      return
    end
    return if @done||[ABOVE,*BELOW].include?([$game_player.x,$game_player.y])
    return if [ABOVE,*BELOW].any?{|xy|$game_map.events.values.any?{|e|[e.x,e.y]==xy}}
    spawn!
  rescue StandardError,ScriptError=>e
    cleanup! if @records&&!@records.any?{|t|t[:busy]}
    unless @last_error_visit==key
      @last_error_visit=key
      Paldea02.note("MAPID_GALAR_MINE1_WOOBAT_FRAME_REFUSED #{e.class}: #{e.message}")
    end
  end
  def with_detached
    rec=Array(@records);return yield if rec.empty?
    raise IOError,"Mine1 fixed actor busy" if rec.any?{|t|t[:busy]||(pbMapInterpreter.running?&&pbMapInterpreter.instance_variable_get(:@event_id)==t[:eid])}
    detached=rec.select{|t|t[:map].events[t[:eid]].equal?(t[:event])}
    detached.each{|t|t[:map].events.delete(t[:eid])}
    begin;yield;ensure
      detached.each{|t|t[:map].events[t[:eid]]=t[:event] unless t[:map].events.key?(t[:eid])}
    end
  end
  module Lifecycle
    def scene_frame!(scene);r=super;MapIDGalarMineWoobatBridgeCandidate.frame!(scene);r;end
    def title_exit!;MapIDGalarMineWoobatBridgeCandidate.clear_visit!;super;end
    def without_transient_actor_for_save(&b);MapIDGalarMineWoobatBridgeCandidate.with_detached{super(&b)};end
    def authorized?(id,mid,token);super||MapIDGalarMineWoobatBridgeCandidate.authorized?(id,mid,token);end
  end
end
