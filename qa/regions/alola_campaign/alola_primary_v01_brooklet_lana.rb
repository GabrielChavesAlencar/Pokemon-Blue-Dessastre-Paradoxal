# frozen_string_literal: true
require_relative "alola_primary_v01_route5_story"

module BlueAlolaV01BrookletLana
  R=BlueAlolaV01Route5Story
  L=BlueAlolaPrimaryV01Lab
  X=BlueAlolaV01Route2Beach
  MAP=6045
  FIELD=:@blue_alola_v01_brooklet_lana
  ACTORS={
    greet:[2,[38,10],[38,11],8,"Alola V01: Lana na ponte","NPC_USUM_Lana"],
    register:[3,[36,20],[36,21],8,"Alola V01: Lana registra Lapras","NPC_USUM_Lana"],
    launch_second:[4,[30,21],[31,21],4,"Alola V01: Lapras no segundo lago",""],
    launch_third:[5,[42,35],[43,35],4,"Alola V01: Lapras no terceiro lago",""],
  }.freeze

  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end

    def state
      prior=R.state
      return nil unless prior && prior["gladion"]=="won"
      row=$PokemonGlobal.instance_variable_get(FIELD)
      greeted=$game_self_switches[[MAP,2,"A"]]==true
      return :new if row.nil? && !greeted
      return row if greeted && [:greeted,:lapras].include?(row)
      nil
    end

    def owns?(action)
      id,tile,stand,dir,name,graphic=ACTORS.fetch(action)
      ev=X.actor(MAP,[58,48],id,tile,stand,dir,name)
      ev && ev.character_name==graphic &&
        L.exact_commands?(ev.list,[355,0],[["BlueAlolaV01BrookletLana.#{action}"],[]])
    end

    def greet
      @outcome=:blocked
      return @outcome unless state && R.ready? && owns?(:greet)
      return @outcome unless state==:new
      say("Lana: Olá! Sou a capitã Lana. Preciso de ajuda para investigar uns movimentos estranhos na água.")
      say("Lana: Encontre-me à beira do próximo lago.")
      $PokemonGlobal.instance_variable_set(FIELD,:greeted)
      $game_self_switches[[MAP,2,"A"]]=true
      $game_map.need_refresh=true
      @outcome=:greeted
    end

    def register
      @outcome=:blocked
      return @outcome unless state && state!=:new && R.ready? && owns?(:register)
      if state==:lapras
        say("Lana: Use o Lapras para investigar o movimento na água.")
        return @outcome=:already_registered
      end
      say("Lana: Registrei Lapras Paddle no seu Ride Pager. Aproxime-se da ponta do píer e interaja com a água.")
      $PokemonGlobal.instance_variable_set(FIELD,:lapras)
      @outcome=:registered
    end

    def launch_second; launch(:launch_second); end
    def launch_third; launch(:launch_third); end

    def launch(action)
      @outcome=:blocked
      return @outcome unless state==:lapras && R.ready? && owns?(action) && !$PokemonGlobal.surfing &&
        !$PokemonGlobal.diving && $game_player.pbFacingTerrainTag.can_surf_freely
      pbStartSurfing
      @outcome=$PokemonGlobal.surfing ? :paddling : :blocked
    end
  end
end
