# frozen_string_literal: true
require_relative "alola_primary_v01_hano_resort"

module BlueAlolaV01AetherVisit
  P=BlueAlolaV01HanoResort
  X=P::X
  L=P::L
  A=BlueAlolaFirstHauPrimary
  FIELD=:@blue_alola_v01_aether_first_visit
  PORTS={
    into_reception:[6088,[37,23],1,[16,6],[16,7],8,"Alola V01: Docas para recepção Aether",[0,6089,19,21,8,0],2],
    into_dock:[6089,[38,54],1,[19,22],[19,21],2,"Alola V01: Recepção Aether para docas",[0,6088,16,7,2,0],2],
    into_conservation:[6089,[38,54],2,[19,5],[19,6],8,"Alola V01: Recepção Aether para conservação",[0,6089,19,52,8,0],3],
    into_hall:[6089,[38,54],3,[19,53],[19,52],2,"Alola V01: Conservação para recepção Aether",[0,6089,19,6,2,0],3],
  }.freeze
  NPCS={
    dock_faba:[6088,[37,23],2,[29,12],[29,13],8,"Alola V01: Faba nas docas Aether","NPC_USUM_Aether_Foundation_Employee_Man"],
    wicke:[6089,[38,54],4,[19,13],[19,14],8,"Alola V01: Wicke no primeiro encontro","NPC_USUM_Aether_Foundation_Employee_Woman"],
    lusamine:[6089,[38,54],5,[16,34],[16,35],8,"Alola V01: Lusamine na área de conservação","NPC_USUM_Aether_Foundation_Employee_Woman"],
  }.freeze

  class << self
    attr_reader :outcome
    def say(text); pbMessage(text.dup); end
    def ask; pbConfirmMessage("Faba: Podemos embarcar agora para o Paraíso Aether?"); end
    def state
      return nil unless P.invited?
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n=0 if n.nil?
      n if (0..4).include?(n)
    end
    def update(n); $PokemonGlobal.instance_variable_set(FIELD,n); end

    def ready?
      [6088,6089].all? { |i| File.file?("Data/Map#{i}.rxdata") }
    end

    def crossing?(key)
      n=state
      *args,dest,min=PORTS.fetch(key)
      return false unless n && n>=min && ready? && !$PokemonGlobal.surfing
      if defined?(BlueAlolaV01AetherRescueDock) && BlueAlolaV01AetherRescueDock.embarked?
        return false if key==:into_conservation || (key==:into_reception && !BlueAlolaV01AetherRescueDock.cleared?)
      end
      e=X.actor(*args)
      e && e.character_name.empty? && e.opacity==0 &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01AetherVisit.#{key}?"],dest,[],[]])
    end
    def into_reception?; crossing?(:into_reception); end
    def into_dock?; crossing?(:into_dock); end
    def into_conservation?; crossing?(:into_conservation); end
    def into_hall?; crossing?(:into_hall); end

    def owns?(key)
      *args,sprite=NPCS.fetch(key)
      e=X.actor(*args)
      e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherVisit.#{key}"],[]])
    end

    def board
      return :blocked unless ready? && state==0 && P.owns?(:faba) && !$PokemonGlobal.surfing &&
        !$game_temp.player_transferring && $scene.is_a?(Scene_Map)
      return :declined unless ask
      return :blocked unless P.owns?(:faba) && state==0
      say("Você e Hau embarcam para conhecer o Paraíso Aether.")
      update(1)
      pbFadeOutIn do
        $game_temp.player_new_map_id=6088
        $game_temp.player_new_x=31
        $game_temp.player_new_y=19
        $game_temp.player_new_direction=8
        $scene.transfer_player
        $game_map.autoplay
        $game_map.refresh
      end
      A.need(A.position==[6088,31,19] && state==1,"Aether ferry did not reach its owned dock")
      :boarded
    end

    def dock_faba
      n=state
      @outcome=:blocked
      return unless n && n>=1 && owns?(:dock_faba)
      if n==1
        say("Faba: Bem-vindos. Nesta ilha artificial, cuidamos de Pokémon feridos e pesquisamos as Ultra Beasts.")
        say("Faba: Sigam ao elevador. Wicke vai recebê-los.")
        update(2)
        return @outcome=:guided
      end
      @outcome=:already_guided
    end

    def wicke
      n=state
      @outcome=:blocked
      return unless n && n>=2 && owns?(:wicke)
      if n==2
        say("Wicke: Nossa reserva oferece abrigo a Pokémon de várias regiões. O jardim de conservação fica no andar de cima.")
        update(3)
        return @outcome=:guided
      end
      @outcome=:already_guided
    end

    def lusamine
      n=state
      @outcome=:blocked
      return unless n && n>=3 && owns?(:lusamine)
      if n==3
        say("Lusamine: Pokémon de todas as regiões merecem ser amados. Venham ver o espaço onde cuidamos deles.")
        say("Hau: A ilha é maior ainda por dentro!")
        update(4)
        return @outcome=:introduced
      end
      if defined?(BlueAlolaV01FirstNihilego)
        @outcome=BlueAlolaV01FirstNihilego.interact
      else
        @outcome=:awaiting_encounter
      end
    end
  end
end
