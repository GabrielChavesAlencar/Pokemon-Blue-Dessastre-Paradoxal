# Inactive source catalog, exact fixed native climate and body/role pin.
module MapIDGalarFixedRouteVisibleCatalog
  extend self
  def groups;MapIDGalarFixedRouteVisibleSourceData::GROUPS;end
  def yes(v,m);raise "Fixed route visible source #{m}" unless v;true;end
  def base!
    yes(MapIDGalarFirstActorCatalog.base_unchanged?&&MapIDGalarFirstActorOverlayRuntime.configured?&&MapIDGalarDryVisibleBatch01Runtime.source_tables_count==22&&MapIDGalarDryVisibleBatch03Runtime.source_tables_count==6,"existing 350, normal actor releases intact")
  end
  def mask(id)
    g=groups.fetch(id);m=MapIDGalarEncounterPendingData::MASKS.fetch(id)
    yes(m["method"]=="visible_land"&&m["candidate_kind"]=="grass"&&m["map_id"]==g["map_id"]&&m["source_area_id"]==g["source_area_id"]&&m["actor_tag"]==g["actor_tag"]&&m["mask_sha256"]==g["mask_sha256"]&&m["cells"].length==g["cells"]&&[m["width"],m["height"]]==[g["width"],g["height"]],"exact source mask")
    m
  end
  def rows(id,w)
    g=groups.fetch(id);mask(id);ids=g["weather_tables"][w];return [] unless ids
    vals=ids.map do |tid|
      b=MapIDGalarEncounterPendingData::BINDINGS.find{|r|r["mask_id"]==id&&r["table_id"]==tid&&r["source_area_id"]==g["source_area_id"]&&r["condition"].include?(w)}
      t=MapIDGalarCompleteEncounters::TABLES[tid];pool=MapIDGalarCompleteEncounters.reference_rows(tid)
      yes(b&&t&&pool&&t["method"]=="visible_land"&&t["conditions"].include?(w)&&pool.map{|r|r[0]}.sum==100,"exact condition/source weights")
      [t["edition"],tid,pool]
    end
    yes(vals.map(&:first).sort==%w[shield sword],"both editions")
    vals
  end
  def identities(id,w);rows(id,w).flat_map{|_,_,p|p.map{|_,sp,*_|sp}}.uniq.sort;end
  def verify_live?(id,m)
    g=groups.fetch(id);p=g["map_role_pins"]
    return false unless m&&m.map_id==g["map_id"]&&[m.width,m.height]==[g["width"],g["height"]]
    return false unless MapIDGalarEncounterBridge.validate_file(p["map_path"],p["map_sha256"])&&MapIDGalarEncounterBridge.validate_file(p["role_path"],p["role_sha256"])
    raw=Marshal.load(File.binread(p["map_path"]));role=Marshal.load(File.binread(p["role_path"]));actual=m.instance_variable_get(:@map);t=role[1];n=MapIDGalarSelectedEncounterRuntime
    raw.is_a?(RPG::Map)&&t.is_a?(RPG::Tileset)&&actual&&n.same_table?(actual.data,raw.data,[raw.width,raw.height,3])&&m.instance_variable_get(:@tileset_name)==t.tileset_name&&%i[passages priorities terrain_tags].all?{|k|src=t.public_send(k);live=m.instance_variable_get(:"@#{k}");src&&live&&n.same_table?(live,src,[src.xsize])}
  rescue StandardError
    false
  end
  def fixed_tile?(id,xy)
    g=groups.fetch(id)
    MapIDGalarFixedRouteWeather.classify(g["map_id"],*xy).to_s==g["fixed_weather"]
  end
  def context!(id,w)
    base!;g=groups.fetch(id);mask(id)
    yes(defined?(MapIDGalarFixedRouteWeather)&&MapIDGalarFixedRouteWeather.instance_variable_get(:@installed)==true,"actual fixed weather installed")
    yes(MapIDGalarEncounterBridge.region?&&$game_map&&$game_map.map_id==g["map_id"]&&$player&&$player.party.any?{|pk|!pk.egg?}&&$PokemonGlobal.surfing!=true,"actual region/dry party")
    yes(w==g["weather"]&&fixed_tile?(id,[$game_player.x,$game_player.y])&&MapIDGalarSelectedEncounterRuntime.actual_weather(g["map_id"])==w&&verify_live?(id,$game_map),"actual exact source climate and independent body/role")
    true
  end
  def roleproof(cfg)
    id=cfg.fetch("mask_id");g=groups.fetch(id);p=g["map_role_pins"];m=$game_map;n=MapIDGalarActorNativeDriver
    yes(verify_live?(id,m)&&cfg["map_id"]==g["map_id"]&&$PokemonGlobal.surfing!=true,"actual native body/role")
    tile=cfg["tile"];stance=cfg["stance"];dir=n::D.key([tile[0]-stance[0],tile[1]-stance[1]])
    yes(mask(id)["cells"].include?(tile)&&fixed_tile?(id,tile)&&fixed_tile?(id,stance)&&dir&&n.dry?(m,stance)&&n.dry?(m,tile)&&MapIDGalarSelectedEncounterRuntime.tag_number(m.terrain_tag(*tile))==10,"signed climate grass/facing/dry stance")
    reachable=n::D.any?{|d,off|q=[stance[0]+off[0],stance[1]+off[1]];q!=tile&&n.dry?(m,q)&&m.playerPassable?(*stance,d)&&m.playerPassable?(*q,10-d)}
    yes(reachable&&m.playerPassable?(*stance,dir)&&m.playerPassable?(*tile,10-dir),"actual native access without collision changes")
    {map_sha256:p["map_sha256"],role_sha256:p["role_sha256"],native_role_and_body:true,stance_dry_and_reachable:true,tile_dry_and_reachable:true}
  end
  def pick(id,w,tile,rng:Random.new)
    context!(id,w);yes(mask(id)["cells"].include?(tile),"exact signed source tile")
    ed,tid,pool=rows(id,w)[rng.rand(2)];roll=rng.rand(100);level=BlueCampaign.wild_level($player.party)
    yes(level.is_a?(Integer)&&level.between?(1,100),"45% native")
    pool.each do |weight,sp,min,max|
      return {identity:sp,edition:ed,table_id:tid,source_level:min+rng.rand(max-min+1),level:level,weather:w} if roll<weight
      roll-=weight
    end
    raise "source weights"
  end
  def complete_selection!(selection)
    yes(selection.is_a?(Array)&&selection.map{|x|[x[0],x[1]]}.sort==groups.map{|id,g|[id,g["weather"]]}.sort,"explicit all three fixed source contexts, no partial")
  end
end
