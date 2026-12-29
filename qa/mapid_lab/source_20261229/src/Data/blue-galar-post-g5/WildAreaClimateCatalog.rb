# Isolated source catalog. No bind, registration of actors or weather changes.
module MapIDGalarWildAreaClimateCatalog
  extend self
  def groups;MapIDGalarWildAreaClimateSourceData::GROUPS;end
  def dates;MapIDGalarWildAreaClimateSourceData::DATES;end
  def yes(v,m);raise "Wild Area climate source #{m}" unless v;true;end
  def base!
    yes(MapIDGalarFirstActorCatalog.base_unchanged?&&MapIDGalarFirstActorOverlayRuntime.configured?&&MapIDGalarDryVisibleBatch01Runtime.source_tables_count==22,"existing 350 and normal 22 intact")
  end
  def mask(id)
    g=groups.fetch(id);m=MapIDGalarEncounterPendingData::MASKS.fetch(id)
    yes(m["method"]=="visible_land"&&m["candidate_kind"]=="grass"&&m["map_id"]==g["map_id"]&&m["source_area_id"]==g["source_area_id"]&&m["actor_tag"]==g["actor_tag"]&&m["mask_sha256"]==g["mask_sha256"]&&m["cells"].length==g["cells"],"exact source mask #{id}")
    m
  end
  def rows(id,w)
    g=groups.fetch(id);mask(id);tids=g["weather_tables"][w];return [] unless tids
    r=tids.map do |tid|
      b=MapIDGalarEncounterPendingData::BINDINGS.find{|x|x["mask_id"]==id&&x["table_id"]==tid&&x["condition"].include?(w)}
      t=MapIDGalarCompleteEncounters::TABLES[tid];pool=MapIDGalarCompleteEncounters.reference_rows(tid)
      yes(b&&t&&pool&&b["source_area_id"]==g["source_area_id"]&&t["method"]=="visible_land"&&t["conditions"].include?(w)&&pool.map{|row|row[0]}.sum==100,"exact source table/weights #{tid}")
      [t["edition"],tid,pool]
    end
    yes(r.map(&:first).sort==%w[shield sword],"two editions only")
    r
  end
  def identities(id,w);rows(id,w).flat_map{|_,_,pool|pool.map{|_,sp,*_|sp}}.uniq.sort;end
  def context!(id,w)
    base!;g=groups.fetch(id);mask(id)
    yes(MapIDGalarEncounterBridge.region?&&$game_map&&$game_map.map_id==g["map_id"]&&$player&&$player.party.any?{|pk|!pk.egg?},"native region/map/party")
    yes(MapIDGalarSelectedEncounterRuntime.verify_live?($game_map)&&MapIDGalarSelectedEncounterRuntime.actual_weather(g["map_id"])==w,"actual exact live body/role/weather")
    yes(MapIDGalarDailyWeather.hammerlocke?,"native Hammerlocke receipt") if %w[snowstorm sandstorm].include?(w)
    yes(MapIDGalarDailyWeather.champion?,"genuine local champion title") if w=="fog"
    true
  end
  def pick(id,w,tile,rng:Random.new)
    context!(id,w);yes(mask(id)["cells"].include?(tile),"exact signed source tile")
    e,tid,pool=rows(id,w)[rng.rand(2)];roll=rng.rand(100);level=BlueCampaign.wild_level($player.party)
    yes(level.is_a?(Integer)&&level.between?(1,100),"45% native")
    pool.each do |weight,sp,min,max|
      return {identity:sp,edition:e,table_id:tid,source_level:min+rng.rand(max-min+1),level:level,weather:w} if roll<weight
      roll-=weight
    end
    raise "source weights"
  end
  def complete_selection!(selection)
    yes(selection.is_a?(Array)&&!selection.empty?&&selection.uniq==selection,"explicit unique source contexts")
    selection.each do |id,w|
      g=groups.fetch(id)
      yes(dates.key?(w)&&!g["already_active"].include?(w),"pending actual climate only, no replacing normal")
    end
    selection.group_by{|id,w|[groups.fetch(id)["map_id"],w]}.each do |(mid,w),rows|
      expected=groups.select{|_,g|g["map_id"]==mid&&!g["already_active"].include?(w)}.keys.sort
      yes(rows.map(&:first).sort==expected,"all distinct tagged channels of map/climate #{mid}/#{w}")
    end
    true
  end
end
