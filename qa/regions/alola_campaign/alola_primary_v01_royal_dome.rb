# frozen_string_literal: true
require_relative "alola_primary_v01_route6_corridor"

module BlueAlolaV01RoyalDome
  P=BlueAlolaV01Route6Corridor
  X=P::X
  L=P::L
  ROYAL=6004
  DOME=6056
  INTRO=:@blue_alola_v01_royal_intro
  ART="d199a26a75ef838c5e6a74e056e7acd48cc665d834c19c94237ec52710862bf0"
  PORTS={
    into_dome:[ROYAL,[68,43],2,[28,13],[28,14],8,"Alola V01: Royal Avenue para Domo",[0,DOME,14,15,8,0]],
    out_dome:[DOME,[28,42],1,[14,16],[14,15],2,"Alola V01: Domo para Royal Avenue",[0,ROYAL,28,14,2,0]],
    into_arena:[DOME,[28,42],3,[14,6],[14,7],8,"Alola V01: Entrada na arena Royal",[0,DOME,14,40,8,0]],
    out_arena:[DOME,[28,42],4,[14,41],[14,40],2,"Alola V01: Arena Royal para saguão",[0,DOME,14,7,2,0]]
  }.freeze
  ACTORS={
    introduction:[2,[14,10],[14,11],8,"Alola V01: Apresentação do Mascarado","AlolaV01KukuiKanto"],
    demonstration:[5,[14,34],[14,35],8,"Alola V01: Demonstração Royal","AlolaV01KukuiKanto"]
  }.freeze

  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def access?; !!(P.state&.include?(:grunt) && File.file?("Data/Map#{DOME}.rxdata")); end
    def introduced?; access? && $PokemonGlobal.instance_variable_get(INTRO)==ART; end

    def crossing?(key)
      return false unless access? && !$PokemonGlobal.surfing &&
        (![:into_arena,:out_arena].include?(key) || introduced?)
      *args,receipt=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01RoyalDome.#{key}?"],receipt,[],[]])
    end
    def into_dome?; crossing?(:into_dome); end
    def out_dome?; crossing?(:out_dome); end
    def into_arena?; crossing?(:into_arena); end
    def out_arena?; crossing?(:out_arena); end

    def owns?(key)
      id,tile,point,dir,name,sprite=ACTORS.fetch(key)
      e=X.actor(DOME,[28,42],id,tile,point,dir,name)
      e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01RoyalDome.#{key}"],[]])
    end

    def introduction
      @outcome=:blocked
      return unless access? && owns?(:introduction)
      if introduced?
        say("Royal Mascarado: As quatro equipes já estão esperando na arena.")
        @outcome=:already_introduced
      else
        say("Royal Mascarado: Quatro treinadores, cada um por si. A rodada acaba assim que um ficar sem Pokémon.")
        say("Royal Mascarado: Na demonstração, você, Hau, Gladion e eu vamos escolher apenas um Pokémon cada.")
        $PokemonGlobal.instance_variable_set(INTRO,ART)
        @outcome=:introduced
      end
    end

    def demonstration
      @outcome=:blocked
      return unless introduced? && owns?(:demonstration)
      if defined?(BlueAlolaV01RoyalPractice)
        @outcome=BlueAlolaV01RoyalPractice.invoke
      else
        say("O Mascarado está preparando a demonstração.")
        @outcome=:not_programmed
      end
      return @outcome
    end
  end
end
