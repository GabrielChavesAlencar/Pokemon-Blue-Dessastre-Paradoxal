# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_second_den"

# Keeps the level on the authored bridge and restricts passage to its banks.
# Does not change the engine tileset or movement outside the Verdant gallery.
module BlueAlolaV01VerdantBridge
  MAP=6032
  Y=15
  WEST=5
  EAST=20
  DECK=6..19
  ART=394
  LEVEL=2
  STEP=:blue_alola_v01_verdant_bridge_step
  ENTER=:blue_alola_v01_verdant_bridge_enter
  DELTAS={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze

  class << self
    def gallery?
      m=$game_map
      m && m.map_id==MAP && [m.width,m.height]==[36,29] &&
        DECK.all? { |x| m.data[x,Y,0]==ART }
    end
    def deck?(x,y); y==Y && DECK.cover?(x); end

    def permitted?(x,y,dir)
      return true unless DELTAS.key?(dir) && gallery?
      dx,dy=DELTAS.fetch(dir)
      return dy.zero? if deck?(x,y)
      return y==Y && [WEST,EAST].include?(x) if deck?(x+dx,y+dy)
      true
    end

    def sync!
      return unless $PokemonGlobal && $game_player && gallery?
      @owns_height=deck?($game_player.x,$game_player.y)
      if @owns_height
        pbBridgeOn(LEVEL) unless $PokemonGlobal.bridge==LEVEL
      else
        pbBridgeOff unless $PokemonGlobal.bridge==0
      end
    end

    def install!
      Game_Player.prepend(Passages) unless Game_Player.ancestors.include?(Passages)
      EventHandlers.add(:on_player_step_taken_can_transfer,STEP,proc { |handled| sync! unless handled[0] })
      EventHandlers.add(:on_enter_map,ENTER,proc do |old_map|
        if gallery?
          sync!
        elsif old_map==MAP && @owns_height && $PokemonGlobal
          pbBridgeOff
          @owns_height=false
        end
      end)
      sync!
    end
  end

  module Passages
    def passable?(x,y,direction,*)
      return false unless BlueAlolaV01VerdantBridge.permitted?(x,y,direction)
      super
    end
  end
end
