# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_reward"

module BlueAlolaV01VerdantPostRecon
  R=BlueAlolaV01VerdantReward
  Q=BlueAlolaV01Route2Recon
  C=BlueAlolaV01VerdantChamber
  S=BlueAlolaV01School
  A=BlueAlolaFirstHauPrimary
  MAP=C::GALLERY
  KEY="alola:usum:verdant:post_trial_recon"
  FIELD=:@blue_alola_v01_verdant_post_recon
  HOOK=:blue_alola_v01_verdant_post_recon
  ACTORS={8=>[19,7,"AlolaV01KukuiKanto"].freeze,9=>[21,7,"AlolaV01LillieKanto"].freeze}.freeze
  STEPS=[[19,5].freeze,[21,5].freeze,[20,6].freeze].freeze
  LINES={
    "ULTRA_SUN"=>[
      "Chamam isso de Cristal Z? Então vocês vencem provas para conseguir esse poder sem depender de máquinas. Eu sou Dulse.",
      "Eu sou Zossie! Quero entender essa energia e essas esferas que vocês usam para se entender com Pokémon."
    ].freeze,
    "ULTRA_MOON"=>[
      "Sou o capitão Phyco, do Esquadrão de Reconhecimento Ultra. Queremos descobrir de onde vem a energia dos Cristais Z.",
      "Sou Soliera. Vocês passam por essas provas por vontade própria para usar o Poder Z? As Poké Bolas também nos intrigam."
    ].freeze
  }.freeze

  class << self
    def say(line); pbMessage(line); end
    def name(id); "Alola V01: Recon de Verdant #{id-7}"; end

    def exact_page?(event,id)
      row=ACTORS[id]
      return false unless row && event && [event.name,event.x,event.y]==[name(id),*row.first(2)] && event.pages.length==2
      shown,hidden=event.pages
      [shown,hidden].each_with_index.all? do |p,i|
        cond=p.condition
        p.trigger==0 && p.through && p.graphic.opacity==255 &&
          p.graphic.character_name==(i.zero? ? row.last : "") &&
          !cond.switch1_valid && !cond.switch2_valid && !cond.variable_valid &&
          cond.self_switch_valid==(!i.zero?) && cond.self_switch_ch=="A" &&
          BlueAlolaPrimaryV01Lab.exact_commands?(p.list,[0],[[]])
      end
    end

    def state
      reward=R.state
      before=Q.state
      scope=S.seal(KEY)
      return nil unless reward && reward["claimed"] && before && before["seen"] &&
        scope && reward["edition"]==scope["edition"] && before["edition"]==scope["edition"]
      cast=Q::PAIRS[scope["edition"]]
      return nil unless cast && LINES.key?(scope["edition"])
      row=$PokemonGlobal.instance_variable_get(FIELD)
      flags=ACTORS.keys.map { |id| $game_self_switches[[MAP,id,"A"]]==true }
      return scope.merge("seen"=>false,"cast"=>cast).freeze if row.nil? && flags.none?
      row if row==scope.merge("seen"=>true,"cast"=>cast) && flags.all?
    end

    def at_site?
      map=$game_map
      map && map.map_id==MAP && [map.width,map.height]==[36,29] && $game_player &&
        STEPS.include?([$game_player.x,$game_player.y]) && !$PokemonGlobal.surfing &&
        ACTORS.all? do |i,(x,y,sprite)|
          e=map.events[i]
          e && [e.x,e.y,e.character_name,e.trigger,e.name]==[x,y,sprite,0,name(i)] &&
            e.list.map(&:code)==[0] && !$game_self_switches[[MAP,i,"A"]]
        end
    end

    def install!
      EventHandlers.add(:on_player_step_taken_can_transfer,HOOK,proc do |handled|
        next if handled[0] || @token || !$scene.is_a?(Scene_Map) || !$game_player ||
          $game_player.move_route_forcing || pbMapInterpreterRunning? || $game_temp.in_menu ||
          $game_temp.player_transferring || $game_temp.in_battle || !at_site?
        before=state
        next unless before && !before["seen"]
        @token=Object.new
        begin
          handled[0]=play(@token)
        ensure
          @token=nil
        end
      end)
    end

    def play(token)
      return false unless @token && @token.equal?(token) && at_site? && BlueAlolaV01VerdantOffer.verified_gallery?
      before=state
      return false unless before && !before["seen"]
      at=A.position
      LINES.fetch(before["edition"]).zip(before["cast"]).each do |line,speaker|
        say("#{speaker}: #{line}")
      end
      A.need(A.position==at && at_site? && state==before,"Post-trial Recon lost its physical ownership")
      $PokemonGlobal.instance_variable_set(FIELD,before.merge("seen"=>true).freeze)
      ACTORS.each_key { |id| $game_self_switches[[MAP,id,"A"]]=true }
      $game_map.need_refresh=true
      true
    end
  end
end
