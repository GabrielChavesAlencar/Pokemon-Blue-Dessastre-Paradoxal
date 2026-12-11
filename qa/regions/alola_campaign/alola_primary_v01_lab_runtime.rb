# frozen_string_literal: true
require_relative "alola_route01_primary_hala_event"
require_relative "alola_route01_primary_rotom_dex"

# Keep the existing Pokédex object; the Rotom story update must not mint a
# Pokémon, change the bag, overwrite records or bypass Hala's festival.
module BlueAlolaPrimaryV01Lab
  H=BlueAlolaPrimaryHalaHandoff
  D=BlueAlolaPrimaryIkiPokedex
  A=BlueAlolaFirstHauPrimary
  P=BlueAlolaPrimaryRotomDex
  OUT=[6010,53,55].freeze
  INSIDE=[6031,10,12].freeze
  KUKUI=[6031,10,6].freeze
  GUIDE=[6010,42,38].freeze
  GUIDE_FIELD=:@blue_alola_v01_lillie_lab_guide
  GUIDE_NAME="Alola V01: Lillie nos Arredores"
  GUIDE_SCRIPT="BlueAlolaPrimaryV01Lab.guide"
  ENTRY_NAME="Alola V01: laboratório de Kukui"
  EXIT_NAME="Alola V01: saída do laboratório"
  KUKUI_NAME="Alola V01: Kukui e Rotom"
  DOOR_MARKER="AlolaV01KukuiKanto"
  ENTRY_SCRIPT="BlueAlolaPrimaryV01Lab.entering?"
  KUKUI_SCRIPT="BlueAlolaPrimaryV01Lab.kukui"
  LINES=["Kukui: Rotom, pode ajudar este Treinador com o Pokédex?",
         "Rotom Dex: Prazer! Vamos conhecer a Escola de Treinadores."].freeze

  class << self
    attr_reader :outcome

    def context
      return nil unless $player && $bag
      {journey:$PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY),
       victory:$PokemonGlobal.instance_variable_get(H::VICTORY_FIELD),
       reward:$PokemonGlobal.instance_variable_get(H::RING_FIELD),
       inventory:H::REWARD.inventory,trainer_id:$player.id,native_dex:!!D.owned_record?}
    end

    def exact_commands?(list, codes, params)
      list && list.map(&:code)==codes && list.map(&:parameters)==params
    end

    def actor?(id,name,x,y,sprite)
      e=$game_map.events[id]
      i=pbMapInterpreter
      i.running? && e && i.get_self.equal?(e) && !e.through &&
        [e.id,e.name,e.x,e.y,e.character_name,e.trigger]==[id,name,x,y,sprite,0] && e
    end

    def valid_exit_commands?(list)
      return BlueAlolaV01Eclipse.exit_commands?(list) if defined?(BlueAlolaV01Eclipse)
      exact_commands?(list,[201,0],[[0,*OUT,2,0],[]])
    end

    def anchored_lab?
      data=load_data("Data/Map6031.rxdata")
      return false unless [data.width,data.height]==[20,16] && data.events.keys.sort==[1,2]
      door,kukui=data.events.values_at(1,2)
      p=door.pages.first
      q=kukui.pages.first
      [door.x,door.y,door.name,p.trigger,p.graphic.character_name,p.graphic.opacity]==
        [10,14,EXIT_NAME,0,DOOR_MARKER,0] &&
        valid_exit_commands?(p.list) &&
        [kukui.x,kukui.y,kukui.name,q.trigger,q.graphic.character_name]==[10,5,KUKUI_NAME,0,"AlolaV01KukuiKanto"] &&
        exact_commands?(q.list,[355,0],[[KUKUI_SCRIPT],[]])
    rescue Errno::ENOENT
      false
    end

    def guide_claim(input)
      ready=input && P.expected(**input)
      ready && ready.merge("key"=>"alola:usum:route_01:lillie_lab_guide","stage"=>"guided").freeze
    end

    def guided?(input)
      claim=guide_claim(input)
      claim && $PokemonGlobal.instance_variable_get(GUIDE_FIELD)==claim
    end

    def guide
      @outcome=:unavailable
      return @outcome unless A.position==GUIDE && [$game_map.width,$game_map.height]==[68,65] &&
        $game_player.direction==6
      e=actor?(7,GUIDE_NAME,43,38,"AlolaV01LillieKanto")
      return @outcome unless e && exact_commands?(e.list,[355,0],[[GUIDE_SCRIPT],[]])
      expected=guide_claim(context)
      return @outcome unless expected
      prior=$PokemonGlobal.instance_variable_get(GUIDE_FIELD)
      return @outcome=(prior==expected ? :already_guided : :unavailable) if prior
      $PokemonGlobal.instance_variable_set(GUIDE_FIELD,expected)
      announce("Lillie: O Professor Kukui pediu que eu te leve ao laboratório. Fica ao sul, perto da praia.")
      @outcome=:guided
    end

    def entering?
      @outcome=:unavailable
      return false unless A.position==OUT && [$game_map.width,$game_map.height]==[68,65] &&
        $game_player.direction==8
      e=actor?(6,ENTRY_NAME,53,54,DOOR_MARKER)
      return false unless e && e.opacity==0 && exact_commands?(e.list,[111,201,412,0],[[12,ENTRY_SCRIPT],[0,*INSIDE,8,0],[],[]])
      input=context
      unless input && P.expected(**input)
        @outcome=:locked
        announce("A visita ao laboratório só começa depois do festival de Iki.")
        return false
      end
      unless guided?(input)
        @outcome=:wait_for_lillie
        announce("Encontre Lillie perto da sua casa antes de entrar.")
        return false
      end
      return false unless anchored_lab?
      @outcome=:allowed
      true
    end

    def kukui
      @outcome=:unavailable
      return @outcome unless A.position==KUKUI && [$game_map.width,$game_map.height]==[20,16] &&
        $game_player.direction==8
      e=actor?(2,KUKUI_NAME,10,5,"AlolaV01KukuiKanto")
      return @outcome unless e && exact_commands?(e.list,[355,0],[[KUKUI_SCRIPT],[]]) && (input=context) && guided?(input)
      result,r=P.interact(kukui_owned:true,current:$PokemonGlobal.instance_variable_get(P::FIELD),**input)
      if result==:upgraded
        $PokemonGlobal.instance_variable_set(P::FIELD,r)
        LINES.each { |line| announce(line) }
      end
      @outcome=result
    end

    def upgraded?
      input=context
      input && P.upgraded?(current:$PokemonGlobal.instance_variable_get(P::FIELD),**input)
    end

    def announce(line)
      pbMessage(line)
    end
  end
end
