# Independent dry-visible-only source catalog; no global random-pool binding.
module MapIDGalarDryVisibleBatch04Catalog
  extend self
  def groups;MapIDGalarDryVisibleBatch04SourceData::GROUPS;end
  def yes(v,msg);raise "Dry visible batch #{msg}" unless v;true;end
  def base!
    yes(MapIDGalarFirstActorCatalog.base_unchanged?&&MapIDGalarFirstActorOverlayRuntime.configured?&&MapIDGalarDryVisibleBatch01Runtime.source_tables_count==22&&MapIDGalarDryVisibleBatch02Runtime.source_tables_count>0&&MapIDGalarDryVisibleBatch03Runtime.source_tables_count>0,"existing 350 + first actor registry intact")
  end
  def check_mask!(id)
    g=groups.fetch(id);m=MapIDGalarEncounterPendingData::MASKS.fetch(id)
    yes(m["method"]=="visible_land"&&m["candidate_kind"]==pin(id)["modality"]&&m["map_id"]==g["map_id"]&&m["source_area_id"]==g["source_area_id"]&&m["actor_tag"]==g["actor_tag"]&&m["mask_sha256"]==g["mask_sha256"]&&[m["width"],m["height"]]==[g["width"],g["height"]],"signed source mask #{id}")
    m
  end
  def pin(id);MapIDGalarDryVisibleBatch04SourceData::PINS.fetch(id);end
  def verify_live?(id,m)
    g=groups.fetch(id);p=pin(id)
    return false unless m&&m.map_id==g["map_id"]&&p["source_mask_sha256"]==g["mask_sha256"]&&[m.width,m.height]==p["dimensions"]
    return false unless MapIDGalarEncounterBridge.validate_file(p["map_path"],p["map_sha256"])&&MapIDGalarEncounterBridge.validate_file(p["role_path"],p["role_sha256"])
    raw=Marshal.load(File.binread(p["map_path"]));role=Marshal.load(File.binread(p["role_path"]));actual=m.instance_variable_get(:@map);t=role[1]
    n=MapIDGalarSelectedEncounterRuntime
    raw.is_a?(RPG::Map)&&t.is_a?(RPG::Tileset)&&actual&&n.same_table?(actual.data,raw.data,[raw.width,raw.height,3])&&m.instance_variable_get(:@tileset_name)==t.tileset_name&&
      %i[passages priorities terrain_tags].all?{|k|src=t.public_send(k);live=m.instance_variable_get(:"@#{k}");src&&live&&n.same_table?(live,src,[src.xsize])}
  rescue StandardError
    false
  end
  def terrain_ok?(id,m,tile)
    tag=MapIDGalarSelectedEncounterRuntime.tag_number(m.terrain_tag(*tile))
    pin(id)["modality"]=="grass" ? tag==10 : tag!=10&&tag!=99&&!MapIDGalarSelectedEncounterRuntime.fishable?(m,tile)
  end
  def roleproof(cfg)
    id=cfg.fetch("mask_id");g=groups.fetch(id);p=pin(id);m=$game_map;n=MapIDGalarActorNativeDriver
    yes(verify_live?(id,m)&&cfg["map_id"]==g["map_id"]&&$PokemonGlobal.surfing!=true,"independent exact live body/role and dry player")
    tile=cfg["tile"];stance=cfg["stance"];dir=n::D.key([tile[0]-stance[0],tile[1]-stance[1]])
    yes(check_mask!(id)["cells"].include?(tile)&&terrain_ok?(id,m,tile)&&dir&&n.dry?(m,stance)&&n.dry?(m,tile),"signed dry source target/facing")
    reachable=n::D.any?{|d,off|q=[stance[0]+off[0],stance[1]+off[1]];q!=tile&&n.dry?(m,q)&&m.playerPassable?(*stance,d)&&m.playerPassable?(*q,10-d)}
    yes(reachable&&m.playerPassable?(*stance,dir)&&m.playerPassable?(*tile,10-dir),"native dry access without opening collisions")
    if p["modality"]=="cave_floor_candidate"
      yes(n.native_path_exists?(m,p["initial_stance"],stance,tile),"native entrance to cave stance")
      yes(n.native_path_exists?(m,p["initial_stance"],p["exit_stance"],tile),"native cave story path not blocked by actor")
    end
    {map_sha256:p["map_sha256"],role_sha256:p["role_sha256"],native_role_and_body:true,stance_dry_and_reachable:true,tile_dry_and_reachable:true}
  end
  def context!(id)
    base!;g=groups.fetch(id);check_mask!(id)
    yes(MapIDGalarEncounterBridge.region?&&$game_map&&$game_map.map_id==g["map_id"]&&$player&&$player.party.any?{|pk|!pk.egg?},"actual party/map/region")
    yes(verify_live?(id,$game_map)&&$PokemonGlobal.surfing!=true,"actual installed native body/role")
    MapIDGalarSelectedEncounterRuntime.actual_weather(g["map_id"])
  end
  def rows(id,weather)
    g=groups.fetch(id);check_mask!(id);ids=g["weather_tables"][weather]
    return [] unless ids # no default weather, no force, no merge across tags
    vals=ids.map do |tid|
      b=MapIDGalarEncounterPendingData::BINDINGS.find{|r|r["mask_id"]==id&&r["table_id"]==tid&&r["source_area_id"]==g["source_area_id"]&&r["condition"].include?(weather)}
      t=MapIDGalarCompleteEncounters::TABLES[tid];pool=MapIDGalarCompleteEncounters.reference_rows(tid)
      yes(b&&t&&pool&&t["method"]=="visible_land"&&t["conditions"].include?(weather),"exact source table #{tid}")
      [t["edition"],tid,pool]
    end
    yes(vals.map(&:first).sort==%w[shield sword],"both editions only in current climate")
    vals
  end
  def identities(id,weather)
    rows(id,weather).flat_map{|_,_,pool|pool.map{|_,sp,*_|sp}}.uniq.sort
  end
  def pick(id,tile,rng:Random.new)
    weather=context!(id);m=check_mask!(id);yes(m["cells"].include?(tile),"exact source cell")
    vals=rows(id,weather);return nil if vals.empty?
    edition,tid,pool=vals[rng.rand(vals.length)];roll=rng.rand(100)
    level=BlueCampaign.wild_level($player.party);yes(level.is_a?(Integer)&&level.between?(1,100),"native 45%")
    pool.each do |w,sp,min,max|
      return {identity:sp,level:level,source_level:min+rng.rand(max-min+1),table_id:tid,edition:edition,weather:weather,mask_id:id} if roll<w
      roll-=w
    end
    raise "source weights"
  end
end
