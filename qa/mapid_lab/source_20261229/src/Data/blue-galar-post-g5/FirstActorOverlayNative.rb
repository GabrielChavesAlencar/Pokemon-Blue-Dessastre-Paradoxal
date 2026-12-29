# Separate actor source registry; never rebind/replace native random ownership.
# Inactive on load. Only the two explicitly source-proven actor groups and
# one fixed record can be used. Production actor enable remains withheld.
module MapIDGalarFirstActorCatalog
  extend self
  SOURCES={
    "visible"=>{"mask"=>"7017:84:visible_land","area"=>84,"method"=>"visible_land","weather"=>"normal",
      "digest"=>"11cb2e5e113d5f9ab70af3568f5595e88d99a0cd6ca78d9f4be17483fd320ac8",
      "tables"=>["sword:symbol:025:all_weather","shield:symbol:025:all_weather"]},
    "berry"=>{"mask"=>"7147:92:berry_tree","area"=>92,"method"=>"berry_tree","weather"=>"any",
      "digest"=>"21ba020e764f5d3cf7edf1cb28eecde72b74d83b0977fbf165670953c4a413b7",
      "tables"=>["sword:hidden:028:shaking_trees","shield:hidden:028:shaking_trees"]}
  }.freeze
  def base_unchanged?
    MapIDGalarEncounterBridge.approved_count==350&&MapIDGalarCompleteEncounters.bound_count==350&&MapIDGalarSelectedEncounterRuntime.bound?
  end
  def scope!(kind)
    raise "actor catalog requires exact existing 350 binding owner" unless base_unchanged?
    raise "actor catalog outside Galar" unless MapIDGalarEncounterBridge.region?&&$game_map&&$player&&$player.party.any?{|pk|!pk.egg?}
    raise "actor catalog not on actual verified map" unless MapIDGalarSelectedEncounterRuntime.verify_live?($game_map)
    if kind=="static"
      raise "fixed record wrong map" unless $game_map.map_id==7015
      return true
    end
    src=SOURCES.fetch(kind);mask=MapIDGalarEncounterPendingData::MASKS.fetch(src["mask"])
    raise "signed source mask mismatch" unless mask["mask_sha256"]==src["digest"]&&mask["method"]==src["method"]&&mask["map_id"]==$game_map.map_id
    if kind=="visible"
      raise "no artificial weather" unless MapIDGalarSelectedEncounterRuntime.actual_weather($game_map.map_id)==src["weather"]
    else
      raise "native Bay guarded overlay/bike required" unless MapIDGalarBayBeachNativeOverlay.ready?&&MapIDGalarEncounterBridge.gate_receipts(7147,[47,7])[:water_bike]==true
    end
    true
  end
  def source_rows(kind)
    src=SOURCES.fetch(kind)
    rows=src["tables"].map do |id|
      binding=MapIDGalarEncounterPendingData::BINDINGS.find{|b|b["mask_id"]==src["mask"]&&b["table_id"]==id&&b["source_area_id"]==src["area"]&&b["condition"].include?(src["weather"])}
      t=MapIDGalarCompleteEncounters::TABLES[id]
      pool=MapIDGalarCompleteEncounters.reference_rows(id)
      raise "source table mismatch #{id}" unless binding&&t&&pool&&t["method"]==src["method"]&&t["conditions"].include?(src["weather"])
      [t["edition"],id,pool]
    end
    raise "both source editions required" unless rows.map(&:first).sort==%w[shield sword]
    rows
  end
  def pick(kind,xy,rng:Random.new)
    scope!(kind)
    level=BlueCampaign.wild_level($player.party)
    raise "native scale unavailable" unless level.is_a?(Integer)&&level.between?(1,100)
    if kind=="static"
      raise "fixed source zone mismatch" unless MapIDGalarFirstActorSourceData::ELDEGOSS_DECK.include?(xy)
      return {identity: :ELDEGOSS,level:level,source_level:22,table_id:"pkhex-static-87",edition:"both"}
    end
    src=SOURCES.fetch(kind);m=MapIDGalarEncounterPendingData::MASKS.fetch(src["mask"])
    raise "actor source cell mismatch" unless m["cells"].include?(xy)
    opts=source_rows(kind);edition,id,rows=opts[rng.rand(opts.length)];roll=rng.rand(100)
    rows.each do |w,sp,min,max|
      return {identity:sp,level:level,source_level:min+rng.rand(max-min+1),table_id:id,edition:edition} if roll<w
      roll-=w
    end
    raise "source weights unverified"
  end
end

# Native renderer bridge uses existing Scene_Map and its actual map spriteset.
# No new global Scene_Map hook, no replacing existing character sprites.
module MapIDGalarActorNativeDriver
  extend self
  D={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  def require!(x,msg);raise "Galar actor native #{msg}" unless x;true;end
  def render!(event)
    require!($scene.is_a?(Scene_Map)&&$game_map.events[event.id].equal?(event),"live owner map event")
    set=$scene.spriteset($game_map.map_id)
    require!(set&&set.map.equal?($game_map),"exact native map spriteset")
    list=set.instance_variable_get(:@character_sprites)
    require!(list.is_a?(Array)&&!list.any?{|s|s.character.equal?(event)},"no duplicate event sprite")
    sprite=Sprite_Character.new(Spriteset_Map.viewport,event)
    begin
      list<<sprite
      sprite.update
      require!(!sprite.disposed?&&sprite.character.equal?(event)&&sprite.bitmap&&!sprite.bitmap.disposed?&&sprite.src_rect.width>0&&sprite.src_rect.height>0,"actual live bitmap/frame")
      (@owned||={})[sprite.object_id]=[list,sprite,event]
      sprite
    rescue Exception
      list.delete(sprite);sprite.dispose unless sprite.disposed?;raise
    end
  end
  def cleanup!(sprite,event)
    return true unless sprite
    row=@owned&&@owned.delete(sprite.object_id)
    require!(row&&row[1].equal?(sprite)&&row[2].equal?(event),"only owned renderer removed")
    row[0].delete(sprite)
    sprite.dispose unless sprite.disposed?
    if $scene.is_a?(Scene_Map) && (set=$scene.spriteset(event.map.map_id)) && set.map.equal?(event.map)
      list=set.instance_variable_get(:@character_sprites)
      list.select{|s|s.character.equal?(event)}.each{|s|list.delete(s);s.dispose unless s.disposed?} if list.is_a?(Array)
    end
    true
  end
  def roleproof(cfg)
    mid=$game_map.map_id
    require!(MapIDGalarSelectedEncounterRuntime.verify_live?($game_map),"actual effective map body/role")
    proof=MapIDGalarSelectedEncounterReleaseData::PROOFS.values.find{|p|MapIDGalarEncounterPendingData::MASKS.fetch(p["mask_id"])["map_id"]==mid}
    require!(proof,"existing signed 350 native map pin")
    m=$game_map;tile=cfg["tile"];stance=cfg["stance"]
    dir=D.key([tile[0]-stance[0],tile[1]-stance[1]])
    require!(dir&&dry?(m,stance)&&event_free?(m,tile),"real adjacent free stance/target")
    reachable=D.any?{|d,off|q=[stance[0]+off[0],stance[1]+off[1]];q!=tile&&dry?(m,q)&&m.playerPassable?(*stance,d)&&m.playerPassable?(*q,10-d)}
    require!(reachable,"native dry stance access")
    out={map_sha256:proof["map_sha256"],role_sha256:proof["role_sha256"],native_role_and_body:true,stance_dry_and_reachable:true}
    if cfg["kind"]=="berry"
      require!(!m.playerPassable?(*stance,dir),"tree must remain blocked by existing native role")
      out[:tree_still_blocked]=true
    else
      require!(dry?(m,tile)&&m.playerPassable?(*stance,dir)&&m.playerPassable?(*tile,10-dir),"native actor dry reachable cell")
      out[:tile_dry_and_reachable]=true
    end
    out
  end
  def dry?(m,xy);MapIDGalarSelectedEncounterRuntime.dry?(m,xy);end
  def event_free?(m,xy);MapIDGalarSelectedEncounterRuntime.event_free?(m,xy);end
  def adjacent_stances(m,tile)
    D.values.map{|a|[tile[0]+a[0],tile[1]+a[1]]}.select{|xy|dry?(m,xy)}
  end
  def native_path_exists?(m,start,goal,blocked=nil)
    return false unless dry?(m,start)&&dry?(m,goal)
    stack=[start];seen={start=>true};i=0
    while i<stack.length
      xy=stack[i];i+=1;return true if xy==goal
      D.each do |dir,off|
        p=[xy[0]+off[0],xy[1]+off[1]]
        next if seen[p]||p==blocked||!dry?(m,p)
        next unless m.playerPassable?(*xy,dir)&&m.playerPassable?(*p,10-dir)
        seen[p]=true;stack<<p
      end
    end
    false
  end
  # Native spriteset can rebuild after menu/battle. Adopt ONLY the sprite
  # already referring to exact transient actor, or render once if absent.
  def ensure_render!(old,event)
    return nil unless $scene.is_a?(Scene_Map)&&event.map.equal?($game_map)
    set=$scene.spriteset(event.map.map_id)
    return nil unless set&&set.map.equal?(event.map)
    list=set.instance_variable_get(:@character_sprites)
    require!(list.is_a?(Array),"native exact spriteset list")
    matches=list.select{|s|s.character.equal?(event)&&!s.disposed?}
    require!(matches.size<=1,"duplicate actor renderer")
    if old&&!old.disposed?&&matches==[old]
      return old
    end
    if old&&@owned
      row=@owned.delete(old.object_id)
      if row&&row[1].equal?(old)&&row[2].equal?(event)
        row[0].delete(old);old.dispose unless old.disposed?
      end
    end
    return render!(event) if matches.empty?
    sprite=matches.first;sprite.update
    require!(sprite.bitmap&&!sprite.bitmap.disposed?&&sprite.src_rect.width>0&&sprite.src_rect.height>0,"actual rebuilt actor bitmap/frame")
    (@owned||={})[sprite.object_id]=[list,sprite,event]
    sprite
  end
end
