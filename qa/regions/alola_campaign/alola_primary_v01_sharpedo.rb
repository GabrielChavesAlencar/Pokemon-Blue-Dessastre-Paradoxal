# frozen_string_literal: true
require_relative "alola_primary_v01_po_town_request"
module BlueAlolaV01SharpedoJet
  P=BlueAlolaV01PoTownRequest
  T=BlueAlolaV01TaurosCharge
  A=P::A
  X=P::X
  L=P::L
  MAP=6024
  NEXT=6025
  MOUNT="Followers/SHARPEDO"
  SESS=:@blue_alola_v01_sharpedo_mounted
  CROSS=:@blue_alola_v01_sharpedo_crossed
  STEP=:blue_alola_v01_sharpedo_step
  ENTER=:blue_alola_v01_sharpedo_enter
  DOCKS={ [34,27]=>[8,34,26], [17,7]=>[2,17,8] }.freeze
  DELTA={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  ROCK=[23,24].freeze
  PORTS={
    into_sixteen:[6024,[48,48],4,[14,0],[14,1],8,"Alola V01: Rota 15 para Rota 16",[0,6025,10,19,8,0]],
    out_sixteen:[6025,[44,27],1,[10,20],[10,19],2,"Alola V01: Rota 16 para Rota 15",[0,6024,14,1,2,0]],
  }.freeze
  class << self
    def route15?; $game_map && $game_map.map_id==MAP && [$game_map.width,$game_map.height]==[48,48]; end
    def allowed?; P.sharpedo_registered? && File.file?("Data/Map#{MAP}.rxdata"); end
    def crossing_done?; allowed? && $PokemonGlobal.instance_variable_get(CROSS)==true; end
    def marine?(x,y)
      return false unless route15? && (1..46).cover?(x) && (1..46).cover?(y)
      map=$game_map
      map.data[x,y,0]==48 && map.data[x,y,2]==0 && map.terrain_tag(x,y).can_surf_freely
    end
    def authorized_boarding?; !!@boarding; end
    def mounted?
      route15? && allowed? && @rider.equal?($game_player) && $PokemonGlobal.surfing &&
        $PokemonGlobal.instance_variable_get(SESS)==true
    end
    def dock
      return nil unless route15? && $game_player
      q=DOCKS[[$game_player.x,$game_player.y]]
      q if q && $game_player.direction==q.first
    end
    def use_pager
      return false unless allowed? && !$PokemonGlobal.surfing && !$PokemonGlobal.diving && !$PokemonGlobal.bicycle &&
        $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring && !$game_player.moving? &&
        !pbMapInterpreterRunning? && pbResolveBitmap("Graphics/Characters/#{MOUNT}")
      q=dock
      return false unless q && marine?(*q[1,2]) && $game_player.can_ride_vehicle_with_follower?
      T.dismount!
      @boarding=true
      @rider=$game_player
      $PokemonGlobal.instance_variable_set(SESS,true)
      pbStartSurfing
      A.need($PokemonGlobal.surfing && (@rider.jumping? || [@rider.x,@rider.y]==q[1,2]),"Sharpedo failed native boarding")
      true
    ensure
      @boarding=false
    end
    def sync!
      return unless $game_player && $PokemonGlobal
      if route15? && allowed? && $PokemonGlobal.surfing &&
         $PokemonGlobal.instance_variable_get(SESS)==true && marine?($game_player.x,$game_player.y)
        unless @rider.equal?($game_player)
          @rider=$game_player
          @rider.set_movement_type(:surfing)
        end
      elsif route15? && !@boarding && $PokemonGlobal.instance_variable_get(SESS)==true && !$PokemonGlobal.surfing
        $PokemonGlobal.instance_variable_set(CROSS,true) if [$game_player.x,$game_player.y]==[17,7]
        $PokemonGlobal.instance_variable_set(SESS,false)
        @rider=nil
      elsif !route15? && @rider
        @rider=nil
        $PokemonGlobal.instance_variable_set(SESS,false)
      end
    end
    def passage?(x,y,d)
      return true unless route15? && DELTA.key?(d)
      dx,dy=DELTA.fetch(d)
      to=[x+dx,y+dy]
      was=marine?(x,y)
      will=marine?(*to)
      return true unless was || will
      return false unless mounted? || authorized_boarding?
      return DOCKS.key?(to) if was && !will
      true
    end
    def charge_enabled?; Input.press?(Input::BACK); end
    def rock
      e=route15? && $game_map.events[5]
      e if e && [e.x,e.y]==ROCK && e.name=="Alola V01: Rocha quebrável de Sharpedo" &&
        e.character_name=="Object_RockSmash" && !e.through &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01SharpedoJet.rock_hint"],[]])
    end
    def charge(dir)
      return false unless mounted? && charge_enabled? && DELTA.key?(dir) && !$game_player.moving? &&
        !$game_temp.in_menu && !$game_temp.in_battle && !$game_temp.player_transferring && !pbMapInterpreterRunning?
      dx,dy=DELTA.fetch(dir)
      return false unless [$game_player.x+dx,$game_player.y+dy]==ROCK && rock
      $game_self_switches[[MAP,5,"A"]]=true
      $game_map.need_refresh=true
      $game_map.refresh
      true
    end
    def rock_hint
      return false unless rock
      pbMessage("A rocha bloqueia a passagem. Acelere com Sharpedo para quebrá-la.")
      true
    end

    def port?(key)
      return false unless crossing_done? && !$PokemonGlobal.surfing && File.file?("Data/Map#{NEXT}.rxdata")
      *args,dst=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01SharpedoJet.#{key}?"],dst,[],[]])
    end
    def into_sixteen?; port?(:into_sixteen); end
    def out_sixteen?; port?(:out_sixteen); end

    def install!
      return false unless T.install!
      Game_Player.prepend(Motion) unless Game_Player.ancestors.include?(Motion)
      Object.prepend(SurfStart) unless Object.ancestors.include?(SurfStart)
      EventHandlers.add(:on_step_taken,STEP,proc { |e| sync! if e.equal?($game_player) })
      EventHandlers.add(:on_enter_map,ENTER,proc { sync! })
      sync!
      true
    end
  end
  module Motion
    def passable?(x,y,d,*)
      return false unless BlueAlolaV01SharpedoJet.passage?(x,y,d)
      super
    end
    def move_generic(d,turn_enabled=true)
      BlueAlolaV01SharpedoJet.charge(d)
      super
    end
    def set_movement_type(type)
      super
      if [:surfing,:surfing_stopped,:surfing_jumping].include?(type) && BlueAlolaV01SharpedoJet.mounted?
        @character_name=BlueAlolaV01SharpedoJet::MOUNT
        self.move_speed=Input.press?(Input::BACK) ? 6 : 5
      end
    end
  end
  module SurfStart
    private
    def pbStartSurfing
      if BlueAlolaV01SharpedoJet.route15? && !BlueAlolaV01SharpedoJet.authorized_boarding?
        return false
      end
      super
    end
  end
end
