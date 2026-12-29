# INACTIVE fixed-route candidate. Requires signed map/role data and actual
# native Game_Screen. Does not claim weather outside source-backed regions.
module MapIDGalarFixedRouteWeather
  extend self
  D=MapIDGalarFixedWeatherSource
  def classify(mid,x,y)
    return D::FIXED[mid] if D::FIXED.key?(mid)
    return nil unless mid==7018 && x.is_a?(Integer) && y.is_a?(Integer)
    @steam||=D::STEAM.to_h{|xy|[xy,true]}
    @ruins||=D::RUINS.to_h{|xy|[xy,true]}
    return :Snow if @steam[[x,y]]
    return :None if @ruins[[x,y]]
    nil
  end
  def context?(mid)
    return false unless [7016,7018,7019,7147].include?(mid) && $game_map && $game_map.map_id==mid
    return false unless defined?(MapIDGalarFirstGym) && MapIDGalarFirstGym.context?
    m=$game_map.metadata
    !!(m && m.outdoor_map && !m.weather)
  end
  def safe?
    $game_temp && $game_player && $game_screen && !$game_temp.in_battle &&
      !$game_temp.player_transferring &&
      !($game_map.respond_to?(:interpreter)&&$game_map.interpreter&&$game_map.interpreter.running?)
  end
  def refresh!(enter:false)
    mid=$game_map&&$game_map.map_id
    unless context?(mid)
      @last=nil
      return false
    end
    return false unless safe?
    kind=classify(mid,$game_player.x,$game_player.y)
    return false unless kind && GameData::Weather.exists?(kind)
    key=[mid,kind,$player&&$player.id]
    return true if !enter && key==@last
    $game_screen.weather(kind,9,0) unless $game_screen.weather_type==kind
    return false unless $game_screen.weather_type==kind
    @last=key.freeze
    true
  end
  def install!
    return true if @installed
    return false unless defined?(MapIDGalarEncounterBridge) && defined?(EventHandlers)
    D::PINS.each{|rel,sha|raise "Fixed weather source pin #{rel}" unless MapIDGalarEncounterBridge.validate_file(rel,sha)}
    EventHandlers.add(:on_enter_map,:mapid_galar_fixed_route_weather,proc{|_old|refresh!(enter:true)})
    # Subarea climate must be set before the local native encounter trigger.
    EventHandlers.add(:on_player_step_taken,:mapid_galar_fixed_route_weather,proc{|*args|refresh!})
    EventHandlers.add(:on_frame_update,:mapid_galar_fixed_route_weather,proc{
      now=Time.now.to_i
      if @tick!=now
        @tick=now;refresh!
      end
    })
    @installed=true
  end
end
