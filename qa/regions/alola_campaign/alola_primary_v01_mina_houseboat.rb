# frozen_string_literal: true
require_relative "alola_primary_v01_ultra_return"
module BlueAlolaV01MinaHouseboat
  R=BlueAlolaV01UltraReturn
  X=R::U::X
  L=R::U::L
  PORTS={
    into_studio:[6009,[52,43],6,[37,12],[37,13],8,"Seafolk Village para casa-barco de Mina",[0,6111,11,15,8,0]],
    into_village:[6111,[23,18],1,[11,16],[11,15],2,"Casa-barco de Mina para Seafolk Village",[0,6009,37,13,2,0]],
  }.freeze
  class << self
    def ready?
      R.rewarded? && File.file?("Data/Map6111.rxdata") && R::U::F.begun?
    end
    def cross?(key)
      return false unless ready? && !$PokemonGlobal.surfing
      *args,label,dest=PORTS.fetch(key)
      e=X.actor(*args,"Alola V01: "+label)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01MinaHouseboat.cross?(:#{key})"],dest,[],[]])
    end
  end
end
