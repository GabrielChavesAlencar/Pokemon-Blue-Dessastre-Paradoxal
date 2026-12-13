# frozen_string_literal: true
require_relative "alola_primary_v01_ancient_poni_path"
require_relative "alola_primary_v01_tauros_iki"
module BlueAlolaV01MachampShove
  P=BlueAlolaV01AncientPoniPath
  A=P::A
  T=BlueAlolaV01TaurosCharge
  MOUNT="Followers/MACHAMP"
  FIELD=:@blue_alola_v01_machamp_shove
  ENTER=:blue_alola_v01_machamp_enter
  ZONES={6075=>[52,43]}.freeze
  class << self
    def licensed?; P.coast_ready? && $bag.has?(T::PAGER) && $PokemonGlobal.instance_variable_get(FIELD)==true; end
    def register
      return :blocked unless P.coast_ready? && P.owns?(:grandma) && $bag.has?(T::PAGER)
      return :already_registered if licensed?
      return :missing_art unless pbResolveBitmap("Graphics/Characters/#{MOUNT}")
      $PokemonGlobal.instance_variable_set(FIELD,true)
      P.say("Avó de Hapu: Registrei o Empurrão de Machamp no seu Ride Pager. Ele consegue mover os blocos pesados das ruínas.")
      :registered
    end
    def zone?
      m=$game_map
      return false unless m
      return true if ZONES[m.map_id]==[m.width,m.height]
      (defined?(BlueAlolaV01PoniStonePuzzle) && BlueAlolaV01PoniStonePuzzle.chamber?) ||
        (defined?(BlueAlolaV01VastPoniThird) && BlueAlolaV01VastPoniThird.zone?)
    end
    def eligible?
      g=$PokemonGlobal
      zone? && licensed? && $game_player && g && !g.bicycle && !g.surfing && !g.diving &&
        !g.ice_sliding && g.bridge.to_i==0 && !pbTerrainTag.must_walk
    end
    def mounted?; @rider && @rider.equal?($game_player) && eligible?; end
    def dismount!
      old=@rider
      return false unless old
      @rider=nil
      if old.equal?($game_player) && !old.moving? && !old.move_route_forcing
        old.refresh_charset
        old.set_movement_type(:walking) if zone?
      end
      true
    end
    def use_pager
      return dismount! if mounted?
      return false unless eligible? && $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring &&
        !$game_player.moving? && !$game_player.move_route_forcing && !pbMapInterpreterRunning? &&
        pbResolveBitmap("Graphics/Characters/#{MOUNT}")
      T.dismount!
      @rider=$game_player
      @rider.set_movement_type(:walking)
      true
    end
    def shove(dir)
      return false unless defined?(BlueAlolaV01PoniStonePuzzle) && mounted? && Input.press?(Input::BACK) &&
        $scene.is_a?(Scene_Map) && !$game_temp.in_menu && !$game_temp.in_battle && !$game_temp.player_transferring &&
        !$game_player.move_route_forcing && !$game_player.moving? && !pbMapInterpreterRunning?
      if defined?(BlueAlolaV01VastPoniThird) && BlueAlolaV01VastPoniThird.zone?
        return BlueAlolaV01VastPoniThird.push(dir)
      end
      BlueAlolaV01PoniStonePuzzle.push(dir)
    end
    def install!
      return false unless T.install!
      Game_Player.prepend(Motion) unless Game_Player.ancestors.include?(Motion)
      EventHandlers.add(:on_enter_map,ENTER,proc { dismount! })
      true
    end
  end
  module Motion
    def set_movement_type(type)
      super
      if [:walking,:walking_stopped,:running].include?(type) && !@move_route_forcing && !@bumping &&
        BlueAlolaV01MachampShove.mounted?
        @character_name=BlueAlolaV01MachampShove::MOUNT
        self.move_speed=4
      end
    end
    def move_generic(dir,turn_enabled=true)
      BlueAlolaV01MachampShove.shove(dir)
      super
    end
  end
end
