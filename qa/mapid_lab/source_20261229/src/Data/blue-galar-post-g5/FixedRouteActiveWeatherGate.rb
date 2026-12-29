# INACTIVE fixed-weather allowlist. Nothing approved by default. This group
# cannot enable Bay, Outer Spikemuth or Route10 climate.
module MapIDGalarActiveFixedWeatherGate
  extend self
  def active_fixed_maps
    return [].freeze unless defined?(MapIDGalarFixedRouteVisibleRuntime)&&MapIDGalarFixedRouteVisibleRuntime.configured?
    MapIDGalarFixedRouteVisibleRuntime.active_fixed_maps
  end
  def allowed?(mid);active_fixed_maps.include?(mid);end
  def install!
    return true if @installed
    return false unless defined?(MapIDGalarFixedRouteWeather)&&MapIDGalarFixedRouteWeather.respond_to?(:context?)
    MapIDGalarFixedRouteWeather.singleton_class.prepend(Scope);@installed=true
  end
  def installed?;@installed==true;end
  module Scope
    def context?(mid);MapIDGalarActiveFixedWeatherGate.allowed?(mid)&&super;end
  end
end
