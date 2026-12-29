# INACTIVE production candidate. Daily Wild Area weather is available only on
# complete, source+native-proven maps. No direct weather assignment/change.
module MapIDGalarActiveDailyWeatherGate
  extend self
  def active_daily_maps
    return [].freeze unless defined?(MapIDGalarWildAreaClimateRuntime)&&MapIDGalarWildAreaClimateRuntime.configured?
    MapIDGalarWildAreaClimateRuntime.active_daily_maps
  end
  def allowed?(mid);active_daily_maps.include?(mid);end
  def install!
    return true if @installed
    return false unless defined?(MapIDGalarDailyWeather)&&MapIDGalarDailyWeather.respond_to?(:context?)
    MapIDGalarDailyWeather.singleton_class.prepend(Scope)
    @installed=true
  end
  def installed?;@installed==true;end
  module Scope
    def context?(mid)
      MapIDGalarActiveDailyWeatherGate.allowed?(mid)&&super
    end
  end
end
