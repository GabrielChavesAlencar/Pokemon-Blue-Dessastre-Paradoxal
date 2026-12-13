# frozen_string_literal: true
require_relative "alola_primary_v01_aether_depart_poni"
module BlueAlolaV01PoniWilds
  P=BlueAlolaV01AetherDepartPoni
  A=P::A
  X=P::X
  L=P::L
  PORTS={
    to_wilds:[6009,4,[26,1],[26,2],8,"Seafolk para Poni Wilds",[0,6074,20,34,8,0]],
    to_village:[6074,1,[20,35],[20,34],2,"Poni Wilds para Seafolk",[0,6009,26,2,2,0]],
    to_beach:[6074,2,[2,25],[3,25],4,"Poni Wilds para Poni Beach",[0,6073,49,35,4,0]],
    from_beach:[6073,1,[50,35],[49,35],6,"Poni Beach para Poni Wilds",[0,6074,3,25,6,0]],
  }.freeze
  class << self
    def ready?
      P.wilds_ready? && [6009,6073,6074].all? { |i| File.file?("Data/Map#{i}.rxdata") }
    end
    def allowed?(key)
      return false unless ready? && !$PokemonGlobal.surfing
      mid,i,xy,at,dir,label,dest=PORTS.fetch(key)
      e=X.actor(mid,[52,43],i,xy,at,dir,"Alola V01: "+label)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01PoniWilds.allowed?(:#{key})"],dest,[],[]])
    end
  end
end
