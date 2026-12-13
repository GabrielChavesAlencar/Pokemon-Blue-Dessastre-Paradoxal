# frozen_string_literal: true
require_relative "alola_primary_v01_poni_stone_puzzle"
module BlueAlolaV01HapuCeremony
  T=BlueAlolaV01PoniStonePuzzle
  X=T::X
  L=T::L
  A=T::A
  M=BlueAlolaV01AetherMansion
  FIELD=:@blue_alola_v01_hapu_ceremony
  ACTORS={
    hapu:[6,[29,7],[29,8],"Cerimônia de Hapu no altar","NPC_USUM_HAPU"],
    lillie:[7,[27,9],[27,10],"Lillie na cerimônia de Hapu","AlolaV01LillieKanto"],
  }.freeze
  VERSION={
    "ULTRA_SUN"=>["Altar of the Sunne","Moon Flute","Sun Flute"],
    "ULTRA_MOON"=>["Altar of the Moone","Sun Flute","Moon Flute"],
  }.freeze
  class << self
    attr_reader :outcome
    def say(text); pbMessage(text.dup); end
    def plan; VERSION[M.edition]; end
    def witnessed?
      T.solved? && plan && $PokemonGlobal.instance_variable_get(FIELD)==M.edition
    end
    def owns?(key)
      i,xy,at,label,sprite=ACTORS.fetch(key)
      e=X.actor(6108,[39,28],i,xy,at,8,"Alola V01: "+label)
      e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01HapuCeremony.#{key}"],[]])
    end
    def hapu
      @outcome=:blocked
      return unless T.solved? && plan && owns?(:hapu)
      return @outcome=:already_witnessed if witnessed?
      altar,given,missing=plan
      say("Uma luz cobre o altar. Tapu Fini reconhece Hapu e lhe entrega uma Pedra Cintilante.")
      say("Hapu: Meu avô foi kahuna de Poni. Hoje assumo o posto que ele deixou.")
      say("Lillie: Eu já trouxe a #{given}. Como podemos encontrar o Pokémon lendário?")
      say("Hapu: No #{altar}, duas flautas iniciam a cerimônia. A #{missing} está em Exeggutor Island.")
      say("Hapu: Voltem a Seafolk Village e peçam ao chefe que os leve até lá.")
      $PokemonGlobal.instance_variable_set(FIELD,M.edition)
      @outcome=:witnessed
    end
    def lillie
      return unless T.solved? && owns?(:lillie)
      say(witnessed? ? "Lillie: Devemos pedir a travessia em Seafolk." : "Lillie: Olhe, Hapu está diante do altar.")
    end
  end
end
