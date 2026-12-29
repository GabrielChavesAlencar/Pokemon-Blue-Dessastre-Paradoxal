# Production actor overlay candidate (INACTIVE). Future explicit mounting only
# after native per-actor source/contact/render/battle/cleanup proofs for both
# versions. No new global map hooks, no old random binder or saves on load.
module MapIDGalarFirstActorOverlayRuntime
  extend self
  EIDS={"visible"=>29801,"berry"=>29802,"static"=>29803}.freeze
  MAPS={"visible"=>7017,"berry"=>7147,"static"=>7015}.freeze
  def yes(v,m);raise "Actor overlay #{m}" unless v;true;end
  def base!;yes(MapIDGalarFirstActorCatalog.base_unchanged?,"existing 350 bindings untouched");end
  def configured?;!!@registry;end
  def setup_verified!(approved_data_sha256:,shake_driver:nil)
    base!;yes(!configured?,"duplicate actor registry")
    path="Data/blue-galar-post-g5/FirstActorApprovedReleaseData.rb"
    yes(MapIDGalarEncounterBridge.validate_file(path,approved_data_sha256),"explicit signed actor release file required")
    load path
    approvals=MapIDGalarFirstActorApprovedReleaseData::RECEIPTS
    yes(approvals.is_a?(Hash)&&!approvals.empty?&&approvals.keys.all?{|k|EIDS.key?(k)},"explicit supported actor kinds")
    staged={}
    approvals.each do |kind,rows|
      yes(rows.is_a?(Array)&&rows.size==2&&rows.map{|p|p["variant"]}.sort==%w[shield sword],"both native actor proofs required")
      rows.each do |p|
        yes(p["approved_after_native_qa"]==true&&%w[native_event native_renderer native_contact native_battle native_cleanup].all?{|k|p[k]==true},"complete actual native actor proof")
        yes(%w[actor_proof_sha256 qa_log_sha256 native_map_sha256 native_role_sha256].all?{|k|p[k].is_a?(String)&&p[k].match?(/\A[0-9a-f]{64}\z/)},"signed native actor proof")
        yes(p["kind"]==kind&&p["map_id"]==MAPS[kind]&&p["battle_outcome"]==1,"exact source actor receipt")
        known=MapIDGalarSelectedEncounterReleaseData::PROOFS.values.find{|r|MapIDGalarEncounterPendingData::MASKS.fetch(r["mask_id"])["map_id"]==MAPS[kind]}
        yes(known&&known["map_sha256"]==p["native_map_sha256"]&&known["role_sha256"]==p["native_role_sha256"],"exact installed 350 body/role pin")
        if kind=="static"
          yes(p["static_record_id"]=="pkhex-static-87"&&p["source_identity"]=="ELDEGOSS"&&MapIDGalarFirstActorSourceData::ELDEGOSS_DECK.include?(p["tile"]),"fixed record/zone")
        else
          src=MapIDGalarFirstActorCatalog::SOURCES.fetch(kind)
          m=MapIDGalarEncounterPendingData::MASKS.fetch(src["mask"])
          yes(p["mask_id"]==src["mask"]&&p["source_mask_sha256"]==src["digest"]&&p["actor_tag"]==m["actor_tag"]&&src["tables"].include?(p["source_table"]),"exact signed actor table")
          if kind=="berry"
            yes(p["tile"]==m["tree_tile"]&&m["cells"].include?(p["stance"]),"exact tree/stance")
          else
            yes(m["cells"].include?(p["tile"]),"exact visible source tile")
          end
        end
      end
      a,b=rows
      yes(%w[tile stance native_map_sha256 native_role_sha256].all?{|z|a[z]==b[z]},"only common native position/stance")
      # QA encounter force does not prove berry shake production outcome. Do not
      # enable tree interaction unless a distinct verified native shake service exists.
      next if kind=="berry"&&(!shake_driver.respond_to?(:call)||rows.any?{|r|r["production_shake_verified"]!=true})
      staged[kind]=a
    end
    yes(!staged.empty?,"no production-ready actor registry rows")
    @registry=staged.freeze;@shake_driver=shake_driver
    MapIDGalarCompleteNativeAdapter.singleton_class.prepend(ActorGeneratedClaim) unless MapIDGalarCompleteNativeAdapter.singleton_class.ancestors.include?(ActorGeneratedClaim)
    true
  end
  def receipt_state
    s=$PokemonGlobal.blue_regions
    s["galar_first_actor_receipts"].is_a?(Hash) ? s["galar_first_actor_receipts"] : {}
  end
  def record!(key,value)
    s=$PokemonGlobal.blue_regions;h=s["galar_first_actor_receipts"]
    unless h.is_a?(Hash);h={};s["galar_first_actor_receipts"]=h;end
    h[key]=value
  end
  def day;Time.now.strftime("%Y-%m-%d");end
  def done?(kind)
    kind=="static" ? receipt_state["pkhex-static-87"]==true :
      kind=="berry" ? receipt_state["galar-tree-92"]==day : false
  end
  # Call only once from an explicitly implemented native map-enter driver AFTER
  # the current map spriteset exists. visit_id is native driver-owned ephemeral
  # receipt; no global hooks installed here. Same visit cannot duplicate spawn.
  def enter_visit!(visit_id)
    return false unless configured?&&visit_id&&$game_map
    key=[$game_map.map_id,visit_id]
    return false if @visit==key
    leave! if @actor
    @visit=key
    kind=MAPS.key($game_map.map_id);p=@registry[kind]
    return false unless p && MapIDGalarEncounterBridge.region? && $player && $player.party.any?{|pk|!pk.egg?} && !done?(kind)
    return false unless MapIDGalarSelectedEncounterRuntime.verify_live?($game_map)
    return false if kind=="visible" && MapIDGalarSelectedEncounterRuntime.actual_weather($game_map.map_id)!="normal"
    return false if kind=="berry" && (!MapIDGalarBayBeachNativeOverlay.ready? || MapIDGalarEncounterBridge.gate_receipts(7147,[47,7])[:water_bike]!=true)
    MapIDGalarFirstActorCatalog.scope!(kind);base!
    tile=p["tile"];stance=p["stance"];eid=EIDS.fetch(kind)
    return false if [$game_player.x,$game_player.y]==tile||$game_map.events.key?(eid)
    c={"kind"=>kind,"map_id"=>$game_map.map_id,"tile"=>tile,"stance"=>stance,"eid"=>eid}
    MapIDGalarActorNativeDriver.roleproof(c)
    choice=kind=="berry" ? nil : MapIDGalarFirstActorCatalog.pick(kind,tile)
    a=kind=="visible" ? MapIDGalarFirstActorSourceData::VISIBLE_ASSETS[choice[:identity].to_s] :
      kind=="berry" ? MapIDGalarFirstActorSourceData::BERRY_ASSET : MapIDGalarFirstActorSourceData::ELDEGOSS_ASSET
    return false unless a
    path="Graphics/Characters/#{a["sprite_name"]}.png"
    yes(MapIDGalarEncounterBridge.validate_file(path,a["sprite_sha256"]),"exact local actor sprite")
    e=RPG::Event.new(*tile);e.id=eid;e.name="Galar actor overlay #{kind}"
    page=e.pages.first;page.trigger=kind=="berry" ? 0 : 1;page.through=false
    page.graphic.character_name=a["sprite_name"];page.graphic.direction=kind=="berry" ? 8 : 2
    page.direction_fix=true if kind=="berry"
    page.list=[RPG::EventCommand.new(355,0,["MapIDGalarFirstActorOverlayRuntime.dispatch(self)"]),RPG::EventCommand.new(0,0,[])]
    map=$game_map;event=Game_Event.new(map.map_id,e,map);map.events[eid]=event
    @actor={kind:kind,p:p,event:event,map:map,eid:eid,sprite:nil,choice:choice,token:Object.new,pending:false,busy:false}
    begin
      @actor[:sprite]=MapIDGalarActorNativeDriver.render!(event)
      if kind=="static"
        yes(MapIDGalarActorNativeDriver.native_path_exists?(map,[37,13],[56,13],tile),"real bypass with fixed actor")
      end
      base!
    rescue Exception
      leave!;raise
    end
    true
  end
  def dispatch(interpreter)
    t=@actor;return false unless t&&!t[:busy]&&!t[:pending]
    p=t[:p];kind=t[:kind];map=t[:map]
    return false unless map.equal?($game_map)&&map.events[t[:eid]].equal?(t[:event])&&interpreter.instance_variable_get(:@event_id)==t[:eid]
    dir=MapIDGalarActorNativeDriver::D.key([p["tile"][0]-p["stance"][0],p["tile"][1]-p["stance"][1]])
    return false unless [$game_player.x,$game_player.y]==p["stance"]&&$game_player.direction==dir&&!done?(kind)
    MapIDGalarFirstActorCatalog.scope!(kind);base!
    t[:sprite]=MapIDGalarActorNativeDriver.ensure_render!(t[:sprite],t[:event])
    return false unless t[:sprite]&&!t[:sprite].disposed?
    t[:busy]=true
    begin
      if kind=="berry"
        return false unless @shake_driver.call(t[:event],p)==:encounter # actual service only
        t[:choice]=MapIDGalarFirstActorCatalog.pick(kind,p["stance"])
      end
      id=t[:choice][:identity];level=BlueCampaign.wild_level($player.party)
      definition=GameData::Species.get(id);pk=Pokemon.new(definition.species,level)
      result=MapIDGalarCompleteNativeAdapter.with_actor_identity(pk,id,map.map_id,t[:token]){WildBattle.start_core(pk)}
      if [1,2,3,4].include?(result)
        record!("galar-tree-92",day) if kind=="berry"
        record!("pkhex-static-87",true) if kind=="static"&&[1,4].include?(result)
        t[:pending]=true # interpreter must finish before exact actor is removed
        return true
      end
      false
    ensure
      t[:busy]=false
    end
  end
  def authorized?(id,mid,token)
    t=@actor;t&&t[:busy]&&token.equal?(t[:token])&&t[:choice]&&id==t[:choice][:identity]&&mid==t[:map].map_id
  end
  module ActorGeneratedClaim
    def with_actor_identity(pk,id,mid,token)
      raise "unowned actor battle" unless MapIDGalarFirstActorOverlayRuntime.authorized?(id,mid,token)
      assert_native_identity!(pk,id)
      @generated||=[];claim=[pk.object_id,id.to_sym,mid];@generated<<claim
      begin;yield;ensure;@generated.delete(claim);end
    end
  end
  # Native driver may call after interpreter update. Never remove event mid-script.
  def tick!
    leave! if @actor&&@actor[:pending]&&!@actor[:busy]&&(!pbMapInterpreter.running?||!$game_map.equal?(@actor[:map]))
    true
  end
  # SaveData.save_to_file serializes $map_factory, including Game_Map.events.
  # For a normal/auto save while actor is idle, temporarily detach only its
  # transient event for synchronous serialization; restore exact same object.
  # Never serialize a running actor interpreter; native Game.save reports
  # failure (manual save UI is already blocked during running event).
  def without_transient_actor_for_save
    t=@actor;return yield unless t
    if t[:busy] || (pbMapInterpreter.running? && pbMapInterpreter.instance_variable_get(:@event_id)==t[:eid])
      raise IOError,"Transient Galar actor event still running; retry after interaction"
    end
    map=t[:map];event=map.events[t[:eid]]
    return yield unless event.equal?(t[:event]) # nested save already detached
    map.events.delete(t[:eid])
    begin
      yield
    ensure
      if !map.events.key?(t[:eid])
        map.events[t[:eid]]=event
      elsif !map.events[t[:eid]].equal?(event)
        # Do not overwrite a foreign event. Runtime drops only own renderer.
        MapIDGalarActorNativeDriver.cleanup!(t[:sprite],event)
        @actor=nil
      end
    end
  end
  def actor_live?;!!@actor;end
  def scene_frame!(scene)
    return unless configured? && $scene.equal?(scene) && $game_map && $game_temp && $PokemonGlobal && $player
    # No synchronous event drain in production. Wait for actual normal idle.
    return if $game_temp.in_battle || $game_temp.player_transferring || $game_temp.message_window_showing
    key=[$player.id,$game_map.map_id]
    if @scene_visit_key!=key
      leave! if @actor&&!@actor[:busy]
      @scene_visit_key=key;@scene_visit_serial=(@scene_visit_serial||0)+1
      @entered_scene_visit=false
    end
    tick!
    return if pbMapInterpreter.running? || $game_map.events.values.any?{|e|e.starting} || $game_player.moving?
    if @actor&&!@actor[:pending]&&!@actor[:busy]
      if @actor[:map].equal?($game_map)
        @actor[:sprite]=MapIDGalarActorNativeDriver.ensure_render!(@actor[:sprite],@actor[:event])
      else
        leave! # same map ID reloaded; no duplicate spawn within this visit
      end
      return
    end
    return if @entered_scene_visit
    return unless MapIDGalarEncounterBridge.region?&&$player.party.any?{|pk|!pk.egg?}
    set=scene.spriteset($game_map.map_id)
    return unless set&&set.map.equal?($game_map)
    @entered_scene_visit=true
    enter_visit!(@scene_visit_serial)
  rescue StandardError=>e
    # Actor overlay failure must not interrupt ordinary base gameplay.
    Paldea02.note("MAPID_GALAR_ACTOR_VISIT_HELD #{e.class}: #{e.message}") if defined?(Paldea02)
    leave! if @actor&&!@actor[:busy]
  end
  def title_exit!
    leave! if @actor&&!@actor[:busy]
    @scene_visit_key=nil;@entered_scene_visit=false;@visit=nil
  end
  def leave!
    t=@actor;return true unless t
    yes(!t[:busy],"actor battle running")
    event=t[:map].events[t[:eid]]
    # Native map may already have been disposed/reloaded. Never remove foreign event.
    t[:event].erase if event.equal?(t[:event])
    MapIDGalarActorNativeDriver.cleanup!(t[:sprite],t[:event])
    t[:map].events.delete(t[:eid]) if event.equal?(t[:event])
    @actor=nil
    base!
  end
end

