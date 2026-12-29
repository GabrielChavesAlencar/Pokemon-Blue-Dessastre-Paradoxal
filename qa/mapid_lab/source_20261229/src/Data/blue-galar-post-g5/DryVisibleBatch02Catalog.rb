# Independent dry-visible-only source catalog; no global random-pool binding.
module MapIDGalarDryVisibleBatch02Catalog
  extend self
  def groups;MapIDGalarDryVisibleBatch02SourceData::GROUPS;end
  def yes(v,msg);raise "Dry visible batch #{msg}" unless v;true;end
  def base!
    yes(MapIDGalarFirstActorCatalog.base_unchanged?&&MapIDGalarFirstActorOverlayRuntime.configured?&&MapIDGalarDryVisibleBatch01Runtime.source_tables_count==22,"existing 350 + first actor registry intact")
  end
  def check_mask!(id)
    g=groups.fetch(id);m=MapIDGalarEncounterPendingData::MASKS.fetch(id)
    yes(m["method"]=="visible_land"&&m["candidate_kind"]=="grass"&&m["map_id"]==g["map_id"]&&m["source_area_id"]==g["source_area_id"]&&m["actor_tag"]==g["actor_tag"]&&m["mask_sha256"]==g["mask_sha256"]&&[m["width"],m["height"]]==[g["width"],g["height"]],"signed source mask #{id}")
    m
  end
  def context!(id)
    base!;g=groups.fetch(id);check_mask!(id)
    yes(MapIDGalarEncounterBridge.region?&&$game_map&&$game_map.map_id==g["map_id"]&&$player&&$player.party.any?{|pk|!pk.egg?},"actual party/map/region")
    yes(MapIDGalarSelectedEncounterRuntime.verify_live?($game_map),"actual installed native body/role")
    yes(g["map_id"]!=7015||MapIDGalarFirstActorOverlayRuntime.done?("static"),"permanent native Eldegoss receipt required")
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
