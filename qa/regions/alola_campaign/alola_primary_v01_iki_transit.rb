# frozen_string_literal: true
require_relative "alola_route01_primary_iki_event"

# Loaded only by the regional QA transit candidate, not by production.
module BlueAlolaPrimaryV01IkiTransit
  CALL = "BlueAlolaPrimaryV01IkiTransit.allowed?"
  ROUTE_NAME = "Alola V01: passagem entre Rota 1 e Iki"
  TOWN_NAME = "Alola V01: passagem entre Iki e Mahalo"
  SECTOR_NAME = "Alola V01: passagem entre setores de Mahalo"
  PORTS = {
    [6010,8,3].freeze => [68,65,4,8,ROUTE_NAME,[0,6000,30,36,8,0].freeze].freeze,
    [6000,30,37].freeze => [40,38,1,2,ROUTE_NAME,[0,6010,8,4,2,0].freeze].freeze,
    [6000,17,0].freeze => [40,38,2,8,TOWN_NAME,[0,6028,12,37,8,0].freeze].freeze,
    [6028,12,38].freeze => [55,39,1,2,TOWN_NAME,[0,6000,17,1,2,0].freeze].freeze,
    [6028,12,0].freeze => [55,39,2,8,SECTOR_NAME,[0,6028,41,37,8,0].freeze].freeze,
    [6028,41,38].freeze => [55,39,3,2,SECTOR_NAME,[0,6028,12,1,2,0].freeze].freeze
  }.freeze

  def self.allowed?
    map,character,player=$game_map,$game_player,$player
    return false unless map && character && player && $PokemonGlobal
    key=[map.map_id,character.x,character.y]
    shape=PORTS[key]
    return false unless shape
    w,h,id,facing,name,transfer=shape
    return false unless [map.width,map.height,character.direction]==[w,h,facing]
    interpreter=pbMapInterpreter
    return false unless interpreter&.running?
    actor=interpreter.get_self
    return false unless actor && actor.id==id && actor.equal?(map.events[id]) &&
      actor.name==name && [actor.x,actor.y,actor.trigger]==[key[1],key[2],1]
    list=actor.list
    return false unless list && list.map(&:code)==[111,201,412,0] &&
      list[0].parameters==[12,CALL] && list[1].parameters==transfer
    journey=$PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
    BlueAlolaPrimaryIkiTransit.win_owned?(player.id,journey,
      AlolaStarterEvent.receipt,BlueAlolaFirstHauPrimary.receipt)
  end
end
