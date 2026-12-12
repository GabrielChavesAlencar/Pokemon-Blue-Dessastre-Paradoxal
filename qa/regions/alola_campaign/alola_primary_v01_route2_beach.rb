# frozen_string_literal: true
require_relative "alola_primary_v01_route2_ambush"

# Draft for the initial physical beach passage only. The following Grunt round
# will register a distinct victory, handle the reward and unlock Crabrawler.
module BlueAlolaV01Route2Beach
  NORTH=BlueAlolaV01HauoliNorth
  A=BlueAlolaFirstHauPrimary
  ROUTE=6011
  BEACH=6035
  CRAB=21
  IN_MARK=20
  OUT_MARK=1
  ENTRY=[1,19].freeze
  BEACH_STAND=[44,40].freeze
  CRAB_STAND=[15,11].freeze
  CRAB_TILE=[16,11].freeze

  def self.actor(map,dimensions,id,xy,stand,direction,name)
    return nil unless $game_map && $game_player && NORTH.ready? &&
      $game_map.map_id==map && [$game_map.width,$game_map.height]==dimensions &&
      A.position==[map,*stand] && $game_player.direction==direction
    o=pbMapInterpreter
    e=o&.running? && o.get_self
    return nil unless e && e.id==id && e.equal?($game_map.events[id]) &&
      [e.x,e.y]==xy && e.name==name && e.trigger==0
    e
  end

  def self.real_port?(e,name,arguments)
    return false unless e && e.list.map(&:code)==[111,201,412,0] &&
      e.list[0].parameters==[12,"BlueAlolaV01Route2Beach.#{name}?"] &&
      e.list[1].parameters==arguments
    true
  end

  def self.can_enter?
    e=actor(ROUTE,[40,36],IN_MARK,[0,19],ENTRY,4,"Alola V01: Rota 2 para Praia Big Wave")
    real_port?(e,"can_enter",[0,BEACH,*BEACH_STAND,4,0])
  end

  def self.can_return?
    e=actor(BEACH,[46,43],OUT_MARK,[45,40],BEACH_STAND,6,"Alola V01: Praia Big Wave para Rota 2")
    real_port?(e,"can_return",[0,ROUTE,*ENTRY,6,0])
  end

  def self.say(text); pbMessage(text); end

  def self.redirect
    e=actor(ROUTE,[40,36],CRAB,CRAB_TILE,CRAB_STAND,6,"Alola V01: Crabrawler bloqueia o norte")
    return false unless e && e.list.map(&:code)==[355,0] &&
      e.list[0].parameters==["BlueAlolaV01Route2Beach.redirect"] &&
      !$game_player.passable?(*CRAB_STAND,6) &&
      $game_self_switches[[ROUTE,CRAB,"A"]]!=true
    say("O Crabrawler bloqueia a passagem. O caminho para a Praia Big Wave fica a oeste.")
    true
  end
end
