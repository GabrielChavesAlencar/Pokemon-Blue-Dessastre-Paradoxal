# frozen_string_literal: true
require_relative "alola_primary_v01_iki_grand_trial"

module BlueAlolaV01TaurosCharge
  T=BlueAlolaV01IkiGrandTrial
  A=BlueAlolaFirstHauPrimary
  X=BlueAlolaV01Route2Beach
  L=BlueAlolaPrimaryV01Lab
  PAGER=T::PAGER
  SIZE={6000=>[40,38],6010=>[68,65]}.freeze
  MOUNT="Followers/TAUROS"
  FACING={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  ENTER=:blue_alola_v01_tauros_enter
  STEP=:blue_alola_v01_tauros_step
  ROCKS={
    6000=>{9=>[[9,9],"Alola V01: Rocha de Tauros em Iki","Object_RockSmash"]}.freeze,
  }.freeze
  STICKER=:@blue_alola_v01_iki_west_sticker

  class << self
    def show(line); pbMessage(line.dup); end

    def licensed?
      mark=T.state
      mark && mark["ride"]=="tauros-charge" && mark["stamp"]=="melemele" && $bag.quantity(PAGER)>0
    end

    def eligible?
      m=$game_map
      g=$PokemonGlobal
      m && SIZE[m.map_id]==[m.width,m.height] && $game_player && g &&
        !g.bicycle && !g.surfing && !g.diving && !g.ice_sliding && g.bridge.to_i==0 &&
        !pbTerrainTag.must_walk
    end

    def mounted?
      @player && @player.equal?($game_player) && eligible? && licensed?
    end

    def dismount!
      return false unless @player
      old=@player
      @player=nil
      if old.equal?($game_player) && !old.moving? && !old.move_route_forcing
        old.refresh_charset
        old.set_movement_type(:walking) if eligible?
      end
      true
    end

    def use_pager
      return dismount! if mounted?
      return false unless eligible? && licensed? && $game_temp &&
        !$game_temp.in_battle && !$game_temp.player_transferring && !pbMapInterpreterRunning? &&
        !$game_player.moving? && pbResolveBitmap("Graphics/Characters/#{MOUNT}")
      @player=$game_player
      @player.set_movement_type(:walking)
      true
    end

    def owned_rock(x,y)
      map=$game_map
      table=map && ROCKS[map.map_id]
      return nil unless table && SIZE[map.map_id]==[map.width,map.height]
      table.each do |id,(tile,name,sprite)|
        e=map.events[id]
        next unless e && [x,y]==tile && [e.x,e.y,e.name,e.character_name,e.trigger]==[*tile,name,sprite,0] &&
          !e.through && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01TaurosCharge.rock_hint"],[]]) &&
          !$game_self_switches[[map.map_id,id,"A"]]
        return e
      end
      nil
    end

    def charge_at(dir)
      return false unless mounted? && FACING.key?(dir) && Input.press?(Input::BACK) &&
        $scene.is_a?(Scene_Map) && !$game_temp.in_menu && !$game_temp.in_battle &&
        !$game_temp.player_transferring && !$game_player.move_route_forcing &&
        !pbMapInterpreterRunning? && !$game_player.moving?
      dx,dy=FACING.fetch(dir)
      x,y=$game_player.x+dx,$game_player.y+dy
      e=owned_rock(x,y)
      return false unless e
      m=$game_map
      $game_self_switches[[m.map_id,e.id,"A"]]=true
      m.need_refresh=true
      m.refresh
      true
    end

    def rock_hint
      e=X.actor(6000,[40,38],9,[9,9],[10,9],4,"Alola V01: Rocha de Tauros em Iki")
      return false unless e && e.equal?(owned_rock(9,9))
      show("Uma rocha bloqueia o adesivo. Aproxime-se com Tauros segurando o botão de correr.")
      true
    end

    def take_iki_sticker
      mark=T.state
      return false unless mark && mark["ride"]=="tauros-charge" && $game_self_switches[[6000,9,"A"]]
      e=X.actor(6000,[40,38],10,[8,9],[9,9],4,"Alola V01: Adesivo oeste de Iki")
      return false unless e && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01TaurosCharge.take_iki_sticker"],[]]) &&
        !$PokemonGlobal.instance_variable_get(STICKER) && !$game_self_switches[[6000,10,"A"]]
      $PokemonGlobal.instance_variable_set(STICKER,mark.merge("sticker"=>"iki_west_house").freeze)
      $game_self_switches[[6000,10,"A"]]=true
      $game_map.need_refresh=true
      show("Você encontrou o adesivo totêmico na parede da casa de Iki.")
      true
    end

    def install!
      handler=ItemHandlers::UseInField[PAGER]
      return false if handler && !handler.equal?(@handler)
      @handler||=proc do |item|
        next false unless item==PAGER
        if defined?(BlueAlolaV01CharizardGlide) && BlueAlolaV01CharizardGlide.eligible?
          BlueAlolaV01CharizardGlide.open_pager
        elsif defined?(BlueAlolaV01MachampShove) && BlueAlolaV01MachampShove.zone?
          BlueAlolaV01MachampShove.use_pager
        elsif defined?(BlueAlolaV01SharpedoJet) && BlueAlolaV01SharpedoJet.route15?
          BlueAlolaV01SharpedoJet.use_pager
        elsif defined?(BlueAlolaV01MudsdaleTrail) && BlueAlolaV01MudsdaleTrail.route12?
          BlueAlolaV01MudsdaleTrail.use_pager
        elsif defined?(BlueAlolaV01StoutlandSearch) && BlueAlolaV01StoutlandSearch.ranch?
          BlueAlolaV01StoutlandSearch.use_pager
        else
          use_pager
        end
      end
      ItemHandlers::UseInField.add(PAGER,@handler) unless handler
      Game_Player.prepend(RideMotion) unless Game_Player.ancestors.include?(RideMotion)
      EventHandlers.add(:on_enter_map,ENTER,proc { dismount! if @player && !eligible? })
      EventHandlers.add(:on_player_step_taken_can_transfer,STEP,proc { |_| dismount! if @player && !eligible? })
      true
    end
  end

  module RideMotion
    def set_movement_type(type)
      super
      if [:walking,:running,:walking_stopped].include?(type) && !@bumping && !@move_route_forcing &&
        BlueAlolaV01TaurosCharge.mounted?
        @character_name=BlueAlolaV01TaurosCharge::MOUNT
        self.move_speed=Input.press?(Input::BACK) ? 6 : 5.5
      end
    end

    def move_generic(dir,turn_enabled=true)
      BlueAlolaV01TaurosCharge.charge_at(dir)
      super
    end
  end
end
