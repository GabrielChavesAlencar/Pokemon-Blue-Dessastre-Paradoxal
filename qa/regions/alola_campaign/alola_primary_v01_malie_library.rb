# frozen_string_literal: true
require_relative "alola_primary_v01_ulaula_arrival"

module BlueAlolaV01MalieLibrary
  P=BlueAlolaV01UlaulaArrival
  X=P::X
  L=P::L
  FIELD=:@blue_alola_v01_malie_book
  PORTS={
    into_library:[6006,[94,52],4,[20,10],[20,11],8,"Alola V01: Malie para a biblioteca",[0,6102,13,15,8,0]],
    out_library:[6102,[28,37],1,[13,16],[13,15],2,"Alola V01: Biblioteca para Malie",[0,6006,20,11,2,0]],
    into_study:[6102,[28,37],2,[22,12],[22,13],8,"Alola V01: Biblioteca para sala de leitura",[0,6102,22,34,8,0]],
    out_study:[6102,[28,37],3,[22,35],[22,34],2,"Alola V01: Sala de leitura para térreo",[0,6102,22,13,2,0]],
  }.freeze
  ACTORS={
    lillie:[6006,[94,52],5,[22,11],[22,12],8,"Alola V01: Lillie na fachada da biblioteca","AlolaV01LillieKanto"],
    acerola:[6102,[28,37],4,[14,30],[14,31],8,"Alola V01: Acerola na sala de leitura","AlolaV01LillieKanto"],
    book:[6102,[28,37],5,[12,30],[12,31],8,"Alola V01: Lillie no andar da biblioteca","AlolaV01LillieKanto"],
  }.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def state
      return nil unless P.route10_requested?
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n=0 if n.nil?
      n if (0..2).include?(n) && ($game_self_switches[[6006,5,"A"]]==true)==(n>=1)
    end
    def studied?; state==2; end
    def record(n); $PokemonGlobal.instance_variable_set(FIELD,n); end

    def owns?(key)
      *args,sprite=ACTORS.fetch(key)
      e=X.actor(*args)
      e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01MalieLibrary.#{key}"],[]])
    end

    def crossing?(key)
      return false unless state && state>=1 && File.file?("Data/Map6102.rxdata") && !$PokemonGlobal.surfing
      *args,dest=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.character_name.empty? && e.opacity==0 &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01MalieLibrary.#{key}?"],dest,[],[]])
    end
    def into_library?; crossing?(:into_library); end
    def out_library?; crossing?(:out_library); end
    def into_study?; crossing?(:into_study); end
    def out_study?; crossing?(:out_study); end

    def lillie
      @outcome=:blocked
      return unless state==0 && owns?(:lillie) && File.file?("Data/Map6102.rxdata")
      say("Lillie: Hapu me ajudou a encontrar a biblioteca. Quero procurar um livro sobre as lendas de Alola para entender o Nebby.")
      say("Lillie: Você vem comigo? Vamos nos encontrar no andar de cima.")
      $game_self_switches[[6006,5,"A"]]=true
      record(1)
      $game_map.need_refresh=true
      @outcome=:agreed
    end

    def acerola
      @outcome=:blocked
      n=state
      return unless n && n>=1 && owns?(:acerola)
      if n==2
        say("Acerola: A Luz de Alola fica aqui, se quiser consultar novamente.")
        return @outcome=:already_read
      end
      say("Acerola: Sou Acerola. O livro que você procura é A Luz de Alola. Ele fazia parte da biblioteca da minha família.")
      say("Lillie: Aqui estão as lendas de Solgaleo e Lunala e sua relação com a luz de Alola. Talvez ajudem a entender o Nebby.")
      say("Acerola: Quando estiver pronto para sua prova, o ônibus da Rota 10 leva ao Monte Hokulani.")
      record(2)
      @outcome=:read
    end

    def book
      return unless state && owns?(:book)
      say(studied? ? "Lillie: Quero guardar o que lemos sobre os guardiões da luz." :
                    "Lillie: Acerola encontrou o volume sobre as lendas. Vamos falar com ela.")
    end
  end
end
