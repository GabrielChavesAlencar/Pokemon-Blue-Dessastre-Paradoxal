# INACTIVE candidate. Retry the already-proven single transient actor slot on
# a genuine native weather transition within a map. No new climate/table
# approval, no weather assignment, no save hook, no new event creation here.
module MapIDGalarActorWeatherReevaluation
  extend self
  VALID=%w[normal overcast rain thunderstorm snow snowstorm intense_sun sandstorm fog].freeze
  def batch(mid)
    return MapIDGalarDryVisibleBatch03Runtime if mid==7018&&defined?(MapIDGalarDryVisibleBatch03Runtime)&&MapIDGalarDryVisibleBatch03Runtime.configured?
    return MapIDGalarDryVisibleBatch01Runtime if (7039..7047).include?(mid)&&defined?(MapIDGalarDryVisibleBatch01Runtime)&&MapIDGalarDryVisibleBatch01Runtime.configured?
    nil
  end
  def eligible?(mid,weather)
    b=batch(mid)
    !!(b&&VALID.include?(weather)&&!b.eligible(mid,weather).empty?)
  end
  def context(scene)
    return nil unless $scene.equal?(scene)&&$game_map&&$game_temp&&$PokemonGlobal&&$player&&$game_player
    mid=$game_map.map_id;return nil unless batch(mid)&&MapIDGalarEncounterBridge.region?&&$player.party.any?{|pk|!pk.egg?}
    weather=MapIDGalarSelectedEncounterRuntime.actual_weather(mid)
    [[$player.id,mid],VALID.include?(weather) ? weather : nil]
  end
  def ready?(scene)
    return false if $game_temp.in_battle||$game_temp.player_transferring||$game_temp.message_window_showing||$game_player.moving?
    return false if pbMapInterpreter.running?||$game_map.events.values.any?{|e|e.starting}
    set=scene.spriteset($game_map.map_id);set&&set.map.equal?($game_map)
  end
  def install!
    return true if @installed
    return false unless defined?(MapIDGalarFirstActorLifecycle)&&MapIDGalarFirstActorLifecycle.instance_variable_get(:@installed)==true&&MapIDGalarFirstActorOverlayRuntime.configured?
    return false unless defined?(MapIDGalarDailyWeather)&&defined?(MapIDGalarFixedRouteWeather)&&MapIDGalarDailyWeather.instance_variable_get(:@installed)==true&&MapIDGalarFixedRouteWeather.instance_variable_get(:@installed)==true
    return false unless MapIDGalarEncounterBridge.approved_count==350&&MapIDGalarDryVisibleBatch01Runtime.source_tables_count==22&&MapIDGalarDryVisibleBatch03Runtime.source_tables_count==6
    MapIDGalarFirstActorOverlayRuntime.singleton_class.prepend(Extension)
    @installed=true
  end
  def installed?;@installed==true;end
  module Extension
    def reset_actor_weather_visit!
      @actor_weather_visit_key=nil;@actor_weather_completed={};@actor_weather_attempted=nil;@actor_weather_last=nil;@actor_weather_pending=nil
    end
    def weather_owned_actor?(t,mid)
      return false unless t&&t[:map].equal?($game_map)&&t[:choice]
      !!((mid==7018&&t[:batch03_id])||((7039..7047).include?(mid)&&t[:batch_id]))
    end
    def dispatch(interpreter)
      t=@actor;mid=$game_map&&$game_map.map_id
      owned=mid&&weather_owned_actor?(t,mid)
      w=t[:choice][:weather] if owned
      result=super
      # Existing dispatch returns true ONLY after an owned native battle
      # reaches an accepted decision; stale weather contact returns false.
      # Despawn due to climate alone never counts as a completed encounter.
      if owned&&result==true&&t[:pending]&&!t[:busy]&&@actor_weather_visit_key==[$player.id,mid]
        @actor_weather_completed[w]=true
      end
      result
    end
    def weather_before_frame(scene)
      c=MapIDGalarActorWeatherReevaluation.context(scene)
      unless c
        reset_actor_weather_visit!
        return nil
      end
      key,w=c;new_visit=(@actor_weather_visit_key!=key)
      if new_visit
        reset_actor_weather_visit!;@actor_weather_visit_key=key;@actor_weather_last=w
      end
      # Actual unknown screen values never become synthetic climates.
      if !new_visit&&w&&w!=@actor_weather_last
        @actor_weather_last=w;@actor_weather_pending=w;@actor_weather_attempted=nil
      end
      [key,w,new_visit,!!@entered_scene_visit]
    end
    def weather_after_frame(scene,before)
      return unless before
      key,w,new_visit,entered=before
      now=MapIDGalarActorWeatherReevaluation.context(scene)
      return unless now&&now[0]==key&&now[1]==w&&w
      mid=key[1];b=MapIDGalarActorWeatherReevaluation
      # Existing lifecycle may have made the ordinary map-entry attempt this
      # frame. Mark it, including a collision/stance refusal: no spin/retry.
      if @scene_visit_key==key&&@entered_scene_visit&&(new_visit||!entered)&&b.eligible?(mid,w)
        @actor_weather_attempted=w
      end
      p=@actor_weather_pending
      return unless p==w
      if @actor_weather_completed[w]||@actor_weather_attempted==w||!b.eligible?(mid,w)
        @actor_weather_pending=nil
        return
      end
      # Never interrupt an actor or event interpreter. Existing chained
      # lifecycle handles stale actor pending cleanup before we retry.
      return if @actor||!@entered_scene_visit||!b.ready?(scene)
      return unless @scene_visit_key==key
      # Advance the existing ephemeral visit serial once, so its own
      # enter_visit! duplicate guard accepts one new eligible weather context.
      # A stale weather despawn is not a battle. Returning to that climate
      # may retry, but no duplicate after genuine battle in this map visit.
      @actor_weather_attempted=w;@actor_weather_pending=nil
      @scene_visit_serial=(@scene_visit_serial||0)+1
      @entered_scene_visit=false
    end
    def scene_frame!(scene)
      before=nil
      begin
        before=weather_before_frame(scene)
      rescue StandardError=>e
        Paldea02.note("MAPID_GALAR_ACTOR_WEATHER_HELD #{e.class}: #{e.message}") if defined?(Paldea02)
      end
      result=super
      begin
        weather_after_frame(scene,before)
      rescue StandardError=>e
        Paldea02.note("MAPID_GALAR_ACTOR_WEATHER_HELD #{e.class}: #{e.message}") if defined?(Paldea02)
      end
      result
    end
    def title_exit!
      super
    ensure
      reset_actor_weather_visit!
    end
  end
end

