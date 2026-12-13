# frozen_string_literal: true
require_relative "alola_primary_v01_lush_totem"

module BlueAlolaV01DimensionalLab
  M=BlueAlolaV01LushTotem
  P=BlueAlolaV01Route6Corridor
  X=P::X
  L=P::L
  CITY=6002
  LAB=6099
  FIELD=:@blue_alola_v01_burnet_lab
  STAMP="alola:usum:dimensional_research_lab_scene"
  PORTS={
    into_city:[6015,[32,40],6,[21,39],[21,38],2,"Alola V01: Rota 6 para Heahea leste",[0,CITY,81,16,2,0]],
    into_six:[CITY,[88,40],10,[81,15],[81,16],8,"Alola V01: Heahea leste para Rota 6",[0,6015,21,38,8,0]],
    into_lab:[CITY,[88,40],11,[67,24],[67,25],8,"Alola V01: Entrada do Laboratório Dimensional",[0,LAB,13,12,8,0]],
    out_lab:[LAB,[27,34],1,[13,13],[13,12],2,"Alola V01: Saída do Laboratório Dimensional",[0,CITY,67,25,2,0]],
    upper:[LAB,[27,34],2,[13,4],[13,5],8,"Alola V01: Elevador para pesquisa dimensional",[0,LAB,13,32,8,0]],
    lower:[LAB,[27,34],3,[13,33],[13,32],2,"Alola V01: Elevador para recepção dimensional",[0,LAB,13,5,2,0]]
  }.freeze
  ACTORS={
    burnet:[4,[13,26],[13,27],8,"Alola V01: Burnet na sala de pesquisa","NPC 28"],
    lillie:[5,[11,26],[11,27],8,"Alola V01: Lillie no Laboratório Dimensional","AlolaV01LillieKanto"],
    hau:[6,[15,26],[15,27],8,"Alola V01: Hau no Laboratório Dimensional","NPC_USUM_Hau"],
    kukui:[7,[12,25],[12,26],8,"Alola V01: Kukui no Laboratório Dimensional","AlolaV01KukuiKanto"]
  }.freeze
  class << self
    attr_reader :outcome
    def say(text); pbMessage(text.dup); end
    def researched?; M.lab_requested? && $PokemonGlobal.instance_variable_get(FIELD)==STAMP; end

    def crossing?(key)
      return false unless P.state&.include?(:grunt) && !$PokemonGlobal.surfing
      if ![:into_city,:into_six].include?(key)
        return false unless M.lab_requested? && File.file?("Data/Map#{LAB}.rxdata")
      end
      *args,dest=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01DimensionalLab.#{key}?"],dest,[],[]])
    end
    def into_city?; crossing?(:into_city); end
    def into_six?; crossing?(:into_six); end
    def into_lab?; crossing?(:into_lab); end
    def out_lab?; crossing?(:out_lab); end
    def upper?; crossing?(:upper); end
    def lower?; crossing?(:lower); end

    def owns?(actor)
      *args,sprite=ACTORS.fetch(actor)
      e=X.actor(LAB,[27,34],*args)
      M.lab_requested? && e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01DimensionalLab.#{actor}"],[]])
    end

    def burnet
      @outcome=:blocked
      return unless owns?(:burnet)
      if researched?
        say("Burnet: Seguimos estudando as fendas e o que vem do outro lado.")
        return @outcome=:already_seen
      end
      say("Kukui: Lillie, Hau, esta é a professora Burnet. Ela dirige o Laboratório de Pesquisa Dimensional.")
      say("Burnet: Às vezes, aparecem fendas sobre Alola. Chamamos essas passagens de Ultra Wormholes.")
      say("Hau: E existe mesmo um outro mundo do lado de lá?")
      say("Burnet: As Ultra Beasts vêm do Ultra Space. Não sabemos ainda quando ou por que as fendas se abrem.")
      say("Lillie: Talvez seja por isso que o Nebby reage quando a luz muda.")
      say("Kukui: Agora siga pelo Túnel do Diglett até Konikoni. Olivia está esperando pela sua grande prova.")
      $PokemonGlobal.instance_variable_set(FIELD,STAMP.freeze)
      @outcome=:seen
    end

    def lillie
      return unless owns?(:lillie)
      say("Lillie: Burnet me acolheu aqui. Ainda tenho muito a entender sobre o Nebby.")
    end
    def hau
      return unless owns?(:hau)
      say("Hau: Ultra Space parece enorme. Vamos encontrar Olivia quando sairmos?")
    end
    def kukui
      return unless owns?(:kukui)
      say(researched? ? "Kukui: Konikoni fica depois do Túnel do Diglett." : "Kukui: Fale com Burnet para conhecer a pesquisa.")
    end
  end
end
