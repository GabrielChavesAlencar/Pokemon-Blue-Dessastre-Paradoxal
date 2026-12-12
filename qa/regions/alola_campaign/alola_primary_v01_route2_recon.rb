# frozen_string_literal: true
require_relative "alola_primary_v01_big_wave_skull"

module BlueAlolaV01Route2Recon
  G=BlueAlolaV01BigWaveSkull
  A=BlueAlolaFirstHauPrimary
  S=BlueAlolaV01School
  KEY="alola:usum:route_02:ultra_recon"
  FIELD=:@blue_alola_v01_route2_recon
  HOOK=:blue_alola_v01_route2_recon
  ACTORS={23=>[20,9,"AlolaV01KukuiKanto"],24=>[22,9,"AlolaV01LillieKanto"]}.freeze
  PAIRS={"ULTRA_SUN"=>%w[Dulse Zossie].freeze,"ULTRA_MOON"=>%w[Phyco Soliera].freeze}.freeze
  class << self
    def say(text); pbMessage(text); end
    def state
      parent=G.state
      scope=S.seal(KEY)
      return nil unless parent && parent["won"] && $game_self_switches[[6011,21,"A"]]==true && scope
      cast=PAIRS[scope["edition"]]
      return nil unless cast
      r=$PokemonGlobal.instance_variable_get(FIELD)
      return scope.merge("seen"=>false,"cast"=>cast).freeze unless r
      expected=scope.merge("seen"=>true,"cast"=>cast)
      return r if r==expected && ACTORS.keys.all? { |i| $game_self_switches[[6011,i,"A"]]==true }
      nil
    end

    def at_site?
      m=$game_map
      m && m.map_id==6011 && [m.width,m.height]==[40,36] && $game_player &&
        $game_player.y==10 && (16..38).cover?($game_player.x) &&
        !$PokemonGlobal.surfing && ACTORS.all? do |i,(x,y,sprite)|
          e=m.events[i]
          e && [e.x,e.y,e.character_name,e.trigger]==[x,y,sprite,0] &&
            e.name=="Alola V01: Ultra Recon Squad #{i-22}" && e.list.map(&:code)==[0] &&
            !$game_self_switches[[6011,i,"A"]]
        end
    end

    def install!
      EventHandlers.add(:on_player_step_taken_can_transfer,HOOK,proc do |handled|
        next if handled[0] || @token || !$scene.is_a?(Scene_Map) || !$game_player ||
          $game_player.move_route_forcing || pbMapInterpreterRunning? || $game_temp.in_menu ||
          $game_temp.player_transferring || $game_temp.in_battle || !at_site?
        s=state
        next unless s && !s["seen"]
        @token=Object.new
        begin
          handled[0]=play(@token)
        ensure
          @token=nil
        end
      end)
    end

    def play(token)
      return false unless @token && @token.equal?(token) && at_site?
      row=state
      return false unless row && !row["seen"]
      where=A.position
      first,second=row["cast"]
      say("#{first}: Estou detectando novamente o poder daquele que rouba a luz.")
      say("#{second}: Vem de perto daqui. Vamos investigar a caverna.")
      A.need(A.position==where && at_site? && state==row,"Recon dialogue lost its location or campaign")
      $PokemonGlobal.instance_variable_set(FIELD,row.merge("seen"=>true).freeze)
      ACTORS.each_key { |id| $game_self_switches[[6011,id,"A"]]=true }
      $game_map.need_refresh=true
      true
    end
  end
end
