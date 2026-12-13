# frozen_string_literal: true
require_relative "alola_primary_v01_ultra_warp_ride"
module BlueAlolaV01MegaloTower
  U=BlueAlolaV01UltraWarpRide
  X=U::X
  L=U::L
  A=U::A
  SHAPE=[31,49].freeze
  PORTS={
    into_tower:[6092,[52,43],3,[26,10],[26,11],8,"Ultra Megalopolis para Megalo Tower",[0,6093,15,18,8,0]],
    into_city:[6093,SHAPE,1,[15,19],[15,18],2,"Megalo Tower para Ultra Megalopolis",[0,6092,26,11,2,0]],
    up:[6093,SHAPE,2,[15,5],[15,6],8,"Elevador de Megalo Tower para plataforma",[0,6093,15,45,8,0]],
    down:[6093,SHAPE,3,[15,46],[15,45],2,"Plataforma para elevador de Megalo Tower",[0,6093,15,6,2,0]],
  }.freeze
  class << self
    def ready?; U.briefed? && File.file?("Data/Map6093.rxdata"); end
    def cross?(key)
      return false unless ready? && !$PokemonGlobal.surfing
      *args,label,dest=PORTS.fetch(key)
      e=X.actor(*args,"Alola V01: "+label)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01MegaloTower.cross?(:#{key})"],dest,[],[]])
    end
  end
end
