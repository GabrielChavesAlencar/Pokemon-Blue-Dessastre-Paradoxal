# frozen_string_literal: true
require_relative "alola_primary_v01_lanakila"
module BlueAlolaV01LanakilaPass
  B=BlueAlolaV01Lanakila
  OUT=[39,103].freeze
  SUMMIT=[26,43].freeze
  CAVE=[37,61].freeze
  PORTS={
    first_out:[6071,CAVE,2,[16,1],[16,2],8,"Caverna inferior para patamar intermediário",[0,6113,22,29,8,0]],
    first_back:[6113,OUT,1,[22,30],[22,29],2,"Patamar intermediário para caverna inferior",[0,6071,16,2,2,0]],
    to_crater:[6113,OUT,2,[10,2],[10,3],8,"Patamar intermediário para cratera",[0,6113,13,67,8,0]],
    from_crater:[6113,OUT,3,[13,68],[13,67],2,"Cratera para patamar intermediário",[0,6113,10,3,2,0]],
    to_second:[6113,OUT,4,[35,53],[34,53],6,"Cratera para caverna de gelo",[0,6071,8,58,8,0]],
    to_crater_from_ice:[6071,CAVE,3,[8,59],[8,58],2,"Caverna de gelo para cratera",[0,6113,34,53,4,0]],
    to_upper:[6071,CAVE,4,[17,32],[17,33],8,"Caverna de gelo para patamar alto",[0,6113,12,98,8,0]],
    to_cave_from_upper:[6113,OUT,5,[12,99],[12,98],2,"Patamar alto para caverna de gelo",[0,6071,17,33,2,0]],
    to_summit:[6113,OUT,6,[18,77],[18,78],8,"Elevador alto para o pico de Lanakila",[0,6114,14,23,8,0]],
    to_elevator:[6114,SUMMIT,1,[14,24],[14,23],2,"Pico de Lanakila para elevador alto",[0,6113,18,78,2,0]],
  }.freeze
  class << self
    def ready?
      B.cleared? && [6071,6113,6114].all? { |id| File.file?("Data/Map#{id}.rxdata") }
    end
    def cross?(key)
      return false unless ready? && !$PokemonGlobal.surfing
      *args,label,dest=PORTS.fetch(key)
      e=B::X.actor(*args,"Alola V01: "+label)
      valid=e && e.opacity==0 && e.character_name.empty? &&
        B::L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01LanakilaPass.cross?(:#{key})"],dest,[],[]])
      if valid && [:to_crater,:to_crater_from_ice].include?(key) && defined?(BlueAlolaV01LanakilaNecrozma)
        BlueAlolaV01LanakilaNecrozma.awaken
      end
      valid
    end
  end
end
