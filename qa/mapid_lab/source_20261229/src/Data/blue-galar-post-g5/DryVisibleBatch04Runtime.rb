# INACTIVE production extension. Add ONLY two-variant, real-weather approved
# source contexts. Reuses actual first actor lifecycle/save guard and one
# transient actor slot; never rebinds or suppresses the existing 350 pools.
module MapIDGalarDryVisibleBatch04Runtime
  extend self
  def cat;MapIDGalarDryVisibleBatch04Catalog;end
  def yes(v,m);raise "Dry visible production #{m}" unless v;true;end
  def configured?;!!@approved;end
  def setup_verified!(release_sha256:)
    cat.base!;yes(!configured?,"duplicate batch")
    path="Data/blue-galar-post-g5/DryVisibleBatch04ApprovedData.rb"
    yes(MapIDGalarEncounterBridge.validate_file(path,release_sha256),"exact approved native batch release")
    load path
    approved=MapIDGalarDryVisibleBatch04ApprovedData::RECEIPTS
    yes(approved.is_a?(Hash)&&!approved.empty?&&approved.keys.all?{|id|cat.groups.key?(id)},"explicit selected source groups")
    staged={}
    approved.each do |id,conditions|
      g=cat.groups.fetch(id);mask=cat.check_mask!(id)
      yes(conditions.is_a?(Hash)&&!conditions.empty?,"explicit climate receipts")
      staged[id]={}
      conditions.each do |weather,rows|
        yes(rows.is_a?(Array)&&rows.size==2&&rows.map{|p|p["variant"]}.sort==%w[shield sword],"two actual variant receipts #{id}/#{weather}")
        source=cat.rows(id,weather);yes(source.length==2,"exact current source condition")
        tables=source.map{|_,tid,_|tid}.sort
        ids=cat.identities(id,weather).map(&:to_s).sort
        known=cat.pin(id)
        rows.each do |p|
          yes(p["approved_after_native_qa"]==true&&p["mask_id"]==id&&p["observed_weather"]==weather&&p["source_tables"]==tables&&p["source_mask_sha256"]==g["mask_sha256"],"exact selected weather/tables")
          yes(p["source_modality"]==cat.pin(id)["modality"]&&(p["source_modality"]=="grass"||p["native_cave_bypass"]==true),"actual cave/dry source modality and native bypass")
          yes(p["map_id"]==g["map_id"]&&p["actor_tag"]==g["actor_tag"]&&mask["cells"].include?(p["tile"])&&p["eid"]==g["eid"],"exact source actor channel/tile")
          yes(known&&known["map_sha256"]==p["native_map_sha256"]&&known["role_sha256"]==p["native_role_sha256"],"independent actual native body/role pin")
          yes(%w[native_renderer native_event native_contact native_battle native_cleanup].all?{|k|p[k]==true}&&p["battle_outcome"]==1,"actual native contact/render/battle/cleanup")
          yes(%w[actor_proof_sha256 qa_log_sha256].all?{|k|p[k].is_a?(String)&&p[k].match?(/\A[0-9a-f]{64}\z/)},"native proof digests")
          render=p["identity_render_proofs"]
          yes(render.all?{|r|a=g["assets"].fetch(r["identity"]);r["visual_fallback_only"]==(a["visual_fallback_only"]==true)&&r["native_registered_form"]==GameData::Species.get(r["identity"].to_sym).form},"all native registered forms and exact visual fallback flags")
          yes(render.map{|r|r["identity"]}.sort==ids&&render.all?{|r|r["native_renderer"]==true&&r["native_identity_trials"].to_i>0&&g["assets"].fetch(r["identity"])["sprite_sha256"]==r["sprite_sha256"]},"all current climate source identities and actual sprites verified")
        end
        a,b=rows;yes(%w[tile stance native_map_sha256 native_role_sha256].all?{|k|a[k]==b[k]},"common native tile/stance both variants")
        staged[id][weather]=a.freeze
      end
      staged[id].freeze
    end
    @approved=staged.freeze
    MapIDGalarFirstActorOverlayRuntime.singleton_class.prepend(Extension)
    true
  end
  def batch_map?(mid)
    configured?&&@approved.keys.any?{|id|cat.groups.fetch(id)["map_id"]==mid}
  end
  def eligible(mid,weather)
    return [] unless configured?&&weather
    @approved.filter_map{|id,conds|[id,conds[weather]] if cat.groups.fetch(id)["map_id"]==mid&&conds[weather]}
  end
  def source_tables_count
    configured? ? @approved.values.flat_map{|conds|conds.values.flat_map{|p|p["source_tables"]}}.uniq.length : 0
  end
  module Extension
    def enter_visit!(visit_id)
      b=MapIDGalarDryVisibleBatch04Runtime
      return super unless $game_map&&b.batch_map?($game_map.map_id)
      return false unless configured?&&visit_id&&MapIDGalarEncounterBridge.region?&&$player&&$player.party.any?{|pk|!pk.egg?}
      key=[$game_map.map_id,visit_id];return false if @visit==key
      leave! if @actor;@visit=key
      weather=MapIDGalarSelectedEncounterRuntime.actual_weather($game_map.map_id)
      groups=b.eligible($game_map.map_id,weather);return false if groups.empty?
      # Single per-visit actor slot is a 2D adaptation. Distinct tagged channels
      # remain independent: select one eligible channel then edition then its
      # untouched source weights. Never merge tables or reroll unavailable art.
      id,p=groups[Random.rand(groups.length)]
      g=b.cat.groups.fetch(id);b.cat.context!(id)
      tile=p["tile"];stance=p["stance"];eid=g["eid"]
      return false if [$game_player.x,$game_player.y]==tile||$game_map.events.key?(eid)
      return false unless b.cat.terrain_ok?(id,$game_map,tile)
      c={"kind"=>"visible","map_id"=>$game_map.map_id,"tile"=>tile,"stance"=>stance,"eid"=>eid,"mask_id"=>id}
      b.cat.roleproof(c)
      choice=b.cat.pick(id,tile);return false unless choice&&choice[:weather]==weather
      a=g["assets"].fetch(choice[:identity].to_s)
      b.yes(MapIDGalarEncounterBridge.validate_file("Graphics/Characters/#{a['sprite_name']}.png",a["sprite_sha256"]),"exact local actor asset")
      e=RPG::Event.new(*tile);e.id=eid;e.name="Galar actor overlay visible"
      page=e.pages.first;page.trigger=1;page.through=false;page.graphic.character_name=a["sprite_name"];page.graphic.direction=2
      page.list=[RPG::EventCommand.new(355,0,["MapIDGalarFirstActorOverlayRuntime.dispatch(self)"]),RPG::EventCommand.new(0,0,[])]
      map=$game_map;event=Game_Event.new(map.map_id,e,map);map.events[eid]=event
      @actor={kind:"visible",p:p,event:event,map:map,eid:eid,sprite:nil,choice:choice,token:Object.new,pending:false,busy:false,batch04_id:id}
      begin
        @actor[:sprite]=MapIDGalarActorNativeDriver.render!(event)
        b.cat.base!
      rescue Exception
        leave!;raise
      end
      true
    end
    def dispatch(interpreter)
      t=@actor;return super unless t&&t[:batch04_id]
      return false if t[:busy]||t[:pending]
      b=MapIDGalarDryVisibleBatch04Runtime;p=t[:p];map=t[:map];id=t[:batch04_id]
      return false unless map.equal?($game_map)&&map.events[t[:eid]].equal?(t[:event])&&interpreter.instance_variable_get(:@event_id)==t[:eid]
      dir=MapIDGalarActorNativeDriver::D.key([p["tile"][0]-p["stance"][0],p["tile"][1]-p["stance"][1]])
      return false unless [$game_player.x,$game_player.y]==p["stance"]&&$game_player.direction==dir
      if b.cat.context!(id)!=t[:choice][:weather]
        t[:pending]=true;return false # stale weather actor never battles
      end
      t[:sprite]=MapIDGalarActorNativeDriver.ensure_render!(t[:sprite],t[:event]);return false unless t[:sprite]&&!t[:sprite].disposed?
      t[:busy]=true
      begin
        identity=t[:choice][:identity];level=BlueCampaign.wild_level($player.party);definition=GameData::Species.get(identity)
        pk=Pokemon.new(definition.species,level)
        result=MapIDGalarCompleteNativeAdapter.with_actor_identity(pk,identity,map.map_id,t[:token]){WildBattle.start_core(pk)}
        if [1,2,3,4].include?(result)
          t[:pending]=true;return true
        end
        false
      ensure
        t[:busy]=false
      end
    end
    def scene_frame!(scene)
      t=@actor
      if t&&t[:batch04_id]&&!t[:busy]&&$game_map&&t[:map].equal?($game_map)
        wet=MapIDGalarSelectedEncounterRuntime.actual_weather($game_map.map_id)
        t[:pending]=true if wet!=t[:choice][:weather]
      end
      super
    end
  end
end
