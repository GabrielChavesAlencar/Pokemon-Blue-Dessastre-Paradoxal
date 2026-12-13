# frozen_string_literal: true
require_relative "alola_primary_v01_charizard_glide"

module BlueAlolaV01HanoResort
  O=BlueAlolaV01OliviaGrandTrial
  X=BlueAlolaV01Route2Beach
  L=BlueAlolaPrimaryV01Lab
  FIELD=:@blue_alola_v01_faba_hano
  PORTS={
    into_resort:[6002,[88,40],13,[87,22],[86,22],6,"Alola V01: Heahea para Hano Grand Resort",[0,6054,1,40,6,0]],
    into_heahea:[6054,[60,55],1,[0,40],[1,40],4,"Alola V01: Hano Grand Resort para Heahea",[0,6002,86,22,4,0]],
    into_beach:[6054,[60,55],2,[59,28],[58,28],6,"Alola V01: Hano Resort para Hano Beach",[0,6055,1,49,6,0]],
    out_beach:[6055,[59,72],1,[0,49],[1,49],4,"Alola V01: Hano Beach para Hano Resort",[0,6054,58,28,4,0]],
    into_lobby:[6054,[60,55],3,[28,16],[28,17],8,"Alola V01: Hano Resort para o saguão",[0,6101,18,19,8,0]],
    out_lobby:[6101,[36,21],1,[18,20],[18,19],2,"Alola V01: Saguão para o Hano Resort",[0,6054,28,17,2,0]]
  }.freeze
  ACTORS={
    faba:[2,[18,7],[18,8],8,"Alola V01: Faba no saguão de Hano","NPC_USUM_Aether_Foundation_Employee_Man"],
    hau:[3,[16,7],[16,8],8,"Alola V01: Hau no saguão de Hano","NPC_USUM_Hau"]
  }.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def invited?; O.hano_requested? && $PokemonGlobal.instance_variable_get(FIELD)=="hano-aether-invite"; end
    def crossing?(key)
      return false unless O.hano_requested? && !$PokemonGlobal.surfing &&
        [6002,6054,6055,6101].all? { |i| File.file?("Data/Map#{i}.rxdata") }
      *args,dest=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.character_name.empty? && e.opacity==0 &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01HanoResort.#{key}?"],dest,[],[]])
    end
    def into_resort?; crossing?(:into_resort); end
    def into_heahea?; crossing?(:into_heahea); end
    def into_beach?; crossing?(:into_beach); end
    def out_beach?; crossing?(:out_beach); end
    def into_lobby?; crossing?(:into_lobby); end
    def out_lobby?; crossing?(:out_lobby); end

    def owns?(key)
      *args,sprite=ACTORS.fetch(key)
      e=X.actor(6101,[36,21],*args)
      e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01HanoResort.#{key}"],[]])
    end

    def faba
      @outcome=:blocked
      return unless O.hano_requested? && owns?(:faba)
      if invited?
        return @outcome=BlueAlolaV01AetherVisit.board if defined?(BlueAlolaV01AetherVisit)
        say("Faba: Quando o barco estiver pronto, podemos ir ao Paraíso Aether.")
        return @outcome=:already_invited
      end
      say("Faba: Obrigado por ajudar no Memorial Hill. Sou Faba, chefe de uma divisão da Fundação Aether.")
      say("Faba: Convido você e Hau a conhecer o Paraíso Aether e os Pokémon que estamos cuidando.")
      $PokemonGlobal.instance_variable_set(FIELD,"hano-aether-invite".freeze)
      @outcome=:invited
    end

    def hau
      return unless owns?(:hau) && O.hano_requested?
      say("Hau: Vamos conhecer a ilha da Fundação Aether assim que você quiser.")
    end
  end
end
