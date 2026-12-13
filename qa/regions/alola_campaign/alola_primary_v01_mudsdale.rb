# frozen_string_literal: true
require_relative "alola_primary_v01_route11_wild"
require_relative "alola_primary_v01_tauros_iki"

module BlueAlolaV01MudsdaleTrail
  E=BlueAlolaV01Route11
  X=E::X
  L=E::L
  A=E::A
  T=BlueAlolaV01TaurosCharge
  S=BlueAlolaV01SophoclesTrial
  FIELD=:@blue_alola_v01_mudsdale_gallop
  MAP=6021
  MOUNT="Followers/MUDSDALE"
  GATE=[[19,16],[23,16],[24,16],[25,16]].freeze
  DELTA={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  ENTER=:blue_alola_v01_mudsdale_enter
  PORTS={
    into_twelve:[6020,[56,22],16,[55,15],[54,15],6,"Alola V01: Rota 11 para Rota 12",[0,6021,1,2,6,0]],
    out_twelve:[6021,[43,53],1,[0,2],[1,2],4,"Alola V01: Rota 12 para Rota 11",[0,6020,54,15,4,0]],
  }.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def route12_ready?
      E.ready? && File.file?("Data/Map#{MAP}.rxdata") && S.mask_given? && $bag.has?(S::CRYSTAL)
    end
    def route12?
      m=$game_map
      m && m.map_id==MAP && [m.width,m.height]==[43,53]
    end
    def licensed?
      route12_ready? && $PokemonGlobal.instance_variable_get(FIELD)==true && $bag.has?(T::PAGER)
    end
    def eligible?
      g=$PokemonGlobal
      route12? && licensed? && $game_player && g && !g.bicycle && !g.surfing && !g.diving &&
        !g.ice_sliding && g.bridge.to_i==0 && !pbTerrainTag.must_walk
    end
    def mounted?; @rider && @rider.equal?($game_player) && eligible?; end
    def dismount!(force=false)
      old=@rider
      return false unless old
      return false if !force && route12? && GATE.include?([old.x,old.y])
      @rider=nil
      if old.equal?($game_player) && !old.moving? && !old.move_route_forcing
        old.refresh_charset
        old.set_movement_type(:walking) if route12?
      end
      true
    end
    def use_pager
      return dismount! if mounted?
      return false unless eligible? && $game_temp && !$game_temp.in_battle && !$game_temp.player_transferring &&
        !$game_player.moving? && !pbMapInterpreterRunning? && pbResolveBitmap("Graphics/Characters/#{MOUNT}")
      T.dismount!
      @rider=$game_player
      @rider.set_movement_type(:walking)
      true
    end

    def port?(key)
      return false unless route12_ready?
      *args,dst=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01MudsdaleTrail.#{key}?"],dst,[],[]])
    end
    def into_twelve?; port?(:into_twelve); end
    def out_twelve?; port?(:out_twelve); end

    def hapu
      @outcome=:blocked
      return unless route12? && route12_ready? && $bag.has?(T::PAGER)
      e=X.actor(MAP,[43,53],2,[3,2],[2,2],6,"Alola V01: Hapu e Mudsdale")
      return unless e && e.character_name=="NPC_USUM_HAPU" &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01MudsdaleTrail.hapu"],[]])
      return @outcome=:already_given if licensed?
      $PokemonGlobal.instance_variable_set(FIELD,true)
      say("Hapu: As pedras da Rota 12 não se atravessam a pé. Registrei o Galope de Mudsdale no seu Ride Pager.")
      @outcome=:licensed
    end

    def permitted?(x,y,d)
      return true unless route12? && DELTA.key?(d)
      dx,dy=DELTA.fetch(d)
      return true unless GATE.include?([x+dx,y+dy])
      mounted?
    end

    def install!
      return false unless T.install!
      Game_Player.prepend(Motion) unless Game_Player.ancestors.include?(Motion)
      EventHandlers.add(:on_enter_map,ENTER,proc { dismount!(true) unless route12? })
      true
    end
  end

  module Motion
    def passable?(x,y,d,*)
      return false unless BlueAlolaV01MudsdaleTrail.permitted?(x,y,d)
      super
    end
    def set_movement_type(type)
      super
      if [:walking,:walking_stopped,:running].include?(type) && !@move_route_forcing &&
        BlueAlolaV01MudsdaleTrail.mounted?
        @character_name=BlueAlolaV01MudsdaleTrail::MOUNT
        self.move_speed=5
      end
    end
  end
end
