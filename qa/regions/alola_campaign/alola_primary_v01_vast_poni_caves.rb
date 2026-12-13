# frozen_string_literal: true
require_relative "alola_primary_v01_vast_poni_entry"
module BlueAlolaV01VastPoniCaves
  E=BlueAlolaV01VastPoniEntry
  A=E::A
  X=E::X
  L=E::L
  I=6109
  SHAPE=[34,81].freeze
  FIELD=:@blue_alola_v01_vast_poni_galleries
  PORTS={
    first_in:[6079,[52,43],5,[16,28],[16,29],8,"Setor baixo para primeira galeria",[0,I,5,20,8,0]],
    first_back:[I,SHAPE,1,[5,21],[5,20],2,"Primeira galeria para setor baixo",[0,6079,16,29,2,0]],
    first_exit:[I,SHAPE,2,[27,10],[27,11],8,"Primeira galeria para patamar intermediário",[0,6079,14,18,6,0]],
    first_return:[6079,[52,43],6,[14,18],[15,18],4,"Patamar intermediário para primeira galeria",[0,I,27,11,2,0]],
    second_in:[6079,[52,43],7,[15,18],[14,18],6,"Patamar intermediário para segunda galeria",[0,I,4,41,8,0]],
    second_back:[I,SHAPE,3,[4,40],[4,41],8,"Segunda galeria para patamar intermediário",[0,6079,15,18,4,0]],
    second_exit:[I,SHAPE,4,[28,33],[28,34],8,"Segunda galeria para patamar superior",[0,6079,37,30,2,0]],
    second_return:[6079,[52,43],8,[37,31],[37,30],2,"Patamar superior para segunda galeria",[0,I,28,34,2,0]],
  }.freeze
  MINIMUM={first_in:0,first_back:0,first_exit:0,first_return:1,second_in:1,second_back:1,second_exit:1,second_return:2}.freeze
  class << self
    def ready?; E.cave_ready? && File.file?("Data/Map6109.rxdata"); end
    def state
      return nil unless ready?
      n=$PokemonGlobal.instance_variable_get(FIELD) || 0
      n if [0,1,2].include?(n)
    end
    def galleries_cleared?; state==2; end
    def cross?(key)
      n=state
      return false unless n && n>=MINIMUM.fetch(key) && !$PokemonGlobal.surfing
      *args,label,dest=PORTS.fetch(key)
      e=X.actor(*args,"Alola V01: "+label)
      return false unless e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01VastPoniCaves.cross?(:#{key})"],dest,[],[]])
      if key==:first_exit && n==0
        $PokemonGlobal.instance_variable_set(FIELD,1)
      elsif key==:second_exit && n==1
        $PokemonGlobal.instance_variable_set(FIELD,2)
      end
      true
    end
  end
end
