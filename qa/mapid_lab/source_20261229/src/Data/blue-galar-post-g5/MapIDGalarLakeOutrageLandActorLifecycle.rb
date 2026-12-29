# Inactive candidate. Existing 7054 land actor registry only: defer until native walking.
module MapIDGalarLakeOutrageLandActorLifecycle
 extend self
 MAP=7054;ID="7054:154:visible_land".freeze
 def ready?;@ready==true;end
 def scope?
  defined?(MapIDGalarWildAreaClimateRuntime)&&MapIDGalarWildAreaClimateRuntime.active_map?(MAP)&&$game_map&&$game_map.map_id==MAP&&$player&&$PokemonGlobal&&MapIDGalarEncounterBridge.region?&&MapIDGalarSixthEighthGyms.water_mode?
 end
 def vehicle?; !!($PokemonGlobal&&($PokemonGlobal.surfing||$PokemonGlobal.bicycle));end
 def key;[$player.id,$game_map.object_id];end
 def weather;MapIDGalarSelectedEncounterRuntime.actual_weather(MAP);end
 def install!
  return true if ready?
  return false unless MapIDGalarWildAreaClimateRuntime.active_map?(MAP)&&MapIDGalarActiveDailyWeatherGate.active_daily_maps.include?(MAP)&&MapIDGalarActorWeatherReevaluation.installed?&&MapIDGalarEncounterBridge.approved_count==350&&MapIDGalarVerifiedVisibleWaterBoot.ready?
  MapIDGalarFirstActorOverlayRuntime.singleton_class.prepend(Extension) unless MapIDGalarFirstActorOverlayRuntime.singleton_class.ancestors.include?(Extension)
  @ready=true
 end
 module Extension
  def enter_visit!(visit_id)
   s=MapIDGalarLakeOutrageLandActorLifecycle
   if s.scope?&&s.vehicle?
    @lake_outage_deferred=s.key
    return false
   end
   super
  end
  def scene_frame!(scene)
   s=MapIDGalarLakeOutrageLandActorLifecycle
   unless s.scope?
    @lake_outage_deferred=nil
    return super
   end
   k=s.key;w=s.weather;@lake_outage_deferred=nil if @lake_outage_deferred&&@lake_outage_deferred!=k
   if s.vehicle?
    t=@actor
    if t&&t[:wild_area_climate_id]==s::ID&&t[:map].equal?($game_map)&&!t[:busy]&&!t[:pending]&&MapIDGalarActorWeatherReevaluation.ready?(scene)
      leave!;@lake_outage_deferred=k
    end
   elsif @lake_outage_deferred==k&&!@actor&&@entered_scene_visit&&@scene_visit_key==[$player.id,s::MAP]&&MapIDGalarActorWeatherReevaluation.ready?(scene)
    # One native walking retry, not a new map visit and never after accepted battle.
    @lake_outage_deferred=nil
    if !(@actor_weather_completed&&@actor_weather_completed[w])&&!MapIDGalarWildAreaClimateRuntime.new_eligible(s::MAP,w).empty?
      @scene_visit_serial=(@scene_visit_serial||0)+1;@entered_scene_visit=false
    end
   end
   super
  end
  def title_exit!
   super
  ensure
   @lake_outage_deferred=nil
  end
 end
end
