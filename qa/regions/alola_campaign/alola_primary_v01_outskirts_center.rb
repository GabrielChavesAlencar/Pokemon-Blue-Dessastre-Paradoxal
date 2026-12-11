# frozen_string_literal: true
require_relative "alola_primary_v01_eclipse"
require_relative "alola_primary_v01_outskirts"

module BlueAlolaV01OutskirtsCenter
  E=BlueAlolaV01Eclipse
  L=BlueAlolaPrimaryV01Lab
  A=BlueAlolaFirstHauPrimary
  H=BlueAlolaPrimaryHalaHandoff
  MAP=6094
  OUT=[6010,30,44].freeze
  ENTRY=[MAP,12,13].freeze
  TUTORIAL=[MAP,12,9].freeze
  COUNTER=[MAP,11,7].freeze
  MARKER="AlolaV01LillieKanto"
  VISIT=:@blue_alola_v01_outskirts_center_visit
  ENTER_SCRIPT="BlueAlolaV01OutskirtsCenter.enter?"
  VISIT_SCRIPT="BlueAlolaV01OutskirtsCenter.visit"
  HEAL_SCRIPT="BlueAlolaV01OutskirtsCenter.nurse"

  class << self
    attr_reader :outcome

    def tell(text); pbMessage(text); end
    def heal_prompt; pbConfirmMessage("Enfermeira: Quer que eu cuide dos seus Pokémon?"); end

    def expected
      owner=H.loan_owner
      owner && E.witnessed? && owner.merge("key"=>"alola:usum:hauoli_outskirts_pokemon_center",
        "stage"=>"visited").freeze
    end

    def visited?
      receipt=expected
      receipt && $PokemonGlobal.instance_variable_get(VISIT)==receipt
    end

    def center_anchor?
      data=load_data("Data/Map#{MAP}.rxdata")
      return false unless data.width==24 && data.height==16 && data.events.keys.sort==[1,2,3]
      door=data.events[1]
      p=door.pages.first
      [door.x,door.y,door.name,p.trigger,p.graphic.character_name,p.graphic.opacity]==
        [12,14,"Alola V01: saída do Centro",0,MARKER,0] &&
        L.exact_commands?(p.list,[201,0],[[0,*OUT,2,0],[]])
    rescue Errno::ENOENT
      false
    end

    def enter?
      @outcome=:unavailable
      return false unless A.position==OUT && [$game_map.width,$game_map.height]==[68,65] &&
        $game_player.direction==8
      e=L.actor?(11,"Alola V01: porta do Centro nos Arredores",30,43,MARKER)
      return false unless e && e.opacity==0 &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,ENTER_SCRIPT],[0,*ENTRY,8,0],[],[]])
      unless expected
        @outcome=:wait_for_eclipse
        return false
      end
      return false unless center_anchor?
      @outcome=:entering
      true
    end

    def visit
      @outcome=:unavailable
      return @outcome unless inside_actor?(2,TUTORIAL,"Alola V01: Lillie no Centro",12,8,VISIT_SCRIPT) &&
        (receipt=expected)
      prior=$PokemonGlobal.instance_variable_get(VISIT)
      return @outcome=(prior==receipt ? :already_visited : :unavailable) if prior
      tell("Lillie: A enfermeira pode recuperar seus Pokémon. Depois, vamos à Escola de Treinadores.")
      $PokemonGlobal.instance_variable_set(VISIT,receipt)
      @outcome=:visited
    end

    def nurse
      @outcome=:unavailable
      return @outcome unless inside_actor?(3,COUNTER,"Alola V01: Enfermagem nos Arredores",11,6,HEAL_SCRIPT) &&
        visited? && !$player.party.empty?
      return @outcome=:declined unless heal_prompt
      return @outcome unless inside_actor?(3,COUNTER,"Alola V01: Enfermagem nos Arredores",11,6,HEAL_SCRIPT) &&
        visited?
      $player.heal_party
      pbSetPokemonCenter
      tell("Enfermeira: Seus Pokémon estão recuperados.")
      @outcome=:healed
    end

    def inside_actor?(id,position,name,x,y,call)
      return false unless A.position==position && [$game_map.width,$game_map.height]==[24,16] &&
        $game_player.direction==8
      e=L.actor?(id,name,x,y,MARKER)
      e && L.exact_commands?(e.list,[355,0],[[call],[]])
    end
  end
end
