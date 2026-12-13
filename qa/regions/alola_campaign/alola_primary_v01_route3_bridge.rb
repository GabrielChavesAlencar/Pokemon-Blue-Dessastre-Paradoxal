# frozen_string_literal: true
require_relative "alola_primary_v01_route3_hau"

module BlueAlolaV01Route3Bridge
  H=BlueAlolaV01Route3Hau
  MAP=6012
  X=29..31
  Y=25..30
  NORTH_BANK=24
  SOUTH_BANK=31
  LEVEL=4
  ART=[[1624,1625,1626],*Array.new(4,[1632,1633,1634]),[1640,1641,1642]].map(&:freeze).freeze
  DELTAS={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  STEP=:blue_alola_v01_route3_bridge_step
  ENTER=:blue_alola_v01_route3_bridge_enter

  def self.on_route?
    m=$game_map
    m && m.map_id==MAP && [m.width,m.height]==[43,44]
  end

  def self.ready?
    return false unless on_route?
    m=$game_map
    Y.all? { |y| X.all? { |x| m.data[x,y,1]==ART[y-Y.begin][x-X.begin] && m.data[x,y,2]==0 } }
  end

  def self.deck?(x,y); X.cover?(x) && Y.cover?(y); end
  def self.bank?(x,y); X.cover?(x) && [NORTH_BANK,SOUTH_BANK].include?(y); end

  def self.released?
    st=H.state
    st && st["rival"]=="advised" && !$PokemonGlobal.surfing
  end

  def self.permitted?(x,y,direction)
    return true unless on_route? && DELTAS.key?(direction)
    dx,dy=DELTAS.fetch(direction)
    xx,yy=x+dx,y+dy
    return true unless deck?(x,y) || deck?(xx,yy)
    return false unless ready? && released?
    (deck?(x,y) || bank?(x,y)) && (deck?(xx,yy) || bank?(xx,yy))
  end

  def self.sync!
    return unless $game_player && $PokemonGlobal
    owned=false
    if ready? && released?
      x,y=$game_player.x,$game_player.y
      owned=deck?(x,y) || bank?(x,y)
    end
    if owned
      pbBridgeOn(LEVEL) unless $PokemonGlobal.bridge==LEVEL
    elsif @owned
      pbBridgeOff
    end
    @owned=owned
  end

  def self.install!
    Game_Player.prepend(Passages) unless Game_Player.ancestors.include?(Passages)
    EventHandlers.add(:on_player_step_taken_can_transfer,STEP,proc { |handled| sync! unless handled[0] })
    EventHandlers.add(:on_enter_map,ENTER,proc { sync! })
    sync!
  end

  module Passages
    def passable?(x,y,direction,*)
      return false unless BlueAlolaV01Route3Bridge.permitted?(x,y,direction)
      super
    end
  end
end
