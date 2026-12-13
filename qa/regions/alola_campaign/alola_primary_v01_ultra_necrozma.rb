# frozen_string_literal: true
require_relative "alola_primary_v01_megalo_tower"
module BlueAlolaV01UltraNecrozma
  T=BlueAlolaV01MegaloTower
  W=T::U::T::W
  FIELD=:@blue_alola_v01_ultra_necrozma_won
  AT=[6093,15,43].freeze
  ID=4
  ART="Followers/NECROZMA"
  PROFILE=[:NECROZMA,3,60,2,:NEUROFORCE,[:PHOTONGEYSER,:SMARTSTRIKE,:POWERGEM,:DRAGONPULSE].freeze,nil].freeze
  TYPES=[:PSYCHIC,:DRAGON].freeze
  AURA=[:ATTACK,1,:DEFENSE,1,:SPECIAL_ATTACK,1,:SPECIAL_DEFENSE,1,:SPEED,1].freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def won?
      T.ready? && $PokemonGlobal.instance_variable_get(FIELD)==true &&
        $game_self_switches[[6093,ID,"A"]]==true
    end
    def owns?
      return false unless T.ready? && !won? && !$PokemonGlobal.surfing
      e=T::X.actor(6093,T::SHAPE,ID,[15,42],AT[1,2],8,"Alola V01: Ultra Necrozma na plataforma")
      e && e.character_name==ART &&
        T::L.exact_commands?(e.list,[355,0],[["BlueAlolaV01UltraNecrozma.challenge"],[]])
    end
    def challenge
      @outcome=:blocked
      return unless owns?
      say("A torre escurece. Necrozma concentra a luz numa nova forma!")
      result=W.play([:ultra_necrozma,:tower],PROFILE,owner:proc { owns? },aura:AURA,types:TYPES)
      return @outcome=result unless result==:won
      pbFadeOutIn do
        $game_self_switches[[6093,ID,"A"]]=true
        $PokemonGlobal.instance_variable_set(FIELD,true)
        $game_map.refresh
      end
      say("A luz volta à Ultra Megalópolis. Você salvou a cidade!")
      @outcome=:won
    end
  end
end
