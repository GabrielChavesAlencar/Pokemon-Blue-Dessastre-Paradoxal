# frozen_string_literal: true
require_relative "alola_route01_primary_hau_event"

module BlueAlolaPrimaryIkiTransit
  NAME = "Alola: passagem entre Rota 1 e Iki"
  TRAIL_NAME = "Alola: passagem entre Iki e Mahalo"
  CALL = "BlueAlolaPrimaryIkiTransit.allowed?"
  PORTS = {
    [6010,8,3].freeze => [68,65,4,8,3,8,NAME,[0,6000,14,24,8,0].freeze].freeze,
    [6000,14,25].freeze => [29,27,1,14,25,2,NAME,[0,6010,8,4,2,0].freeze].freeze,
    [6000,14,1].freeze => [29,27,2,14,1,8,TRAIL_NAME,[0,6028,18,28,8,0].freeze].freeze,
    [6028,18,29].freeze => [26,31,1,18,29,2,TRAIL_NAME,[0,6000,14,2,2,0].freeze].freeze
  }.freeze

  def self.allowed?
    map, player, character = $game_map, $player, $game_player
    return false unless map && character && player && $PokemonGlobal
    port = PORTS[[map.map_id,character.x,character.y]]
    return false unless port
    return false unless owns_port?(map,character,pbMapInterpreter,port)
    journey = $PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
    gift = AlolaStarterEvent.receipt
    win = BlueAlolaFirstHauPrimary.receipt
    win_owned?(player.id,journey,gift,win)
  end

  def self.owns_port?(map,character,interpreter,port)
    w,h,id,x,y,facing,name,transfer = port
    return false unless [map.width,map.height]==[w,h] &&
      [character.x,character.y,character.direction]==[x,y,facing] && interpreter.running?
    actor=interpreter.get_self
    return false unless actor && actor.id==id && actor.equal?(map.events[id]) &&
      actor.name==name && [actor.x,actor.y,actor.trigger]==[x,y,1]
    list=actor.list
    list && list.map(&:code)==[111,201,412,0] && list[0].parameters==[12,CALL] &&
      list[1].parameters==transfer
  end

  def self.win_owned?(trainer,journey,gift,win)
    return false unless journey.is_a?(Hash) && journey["trainer"]==trainer &&
      gift.is_a?(Hash) && win.is_a?(Hash)
    gate=AlolaFirstHauGate.new(owner:journey["owner"],edition:journey["edition"],
      starter_receipt:gift,prior:win,layout: :primary)
    !!(gate.result && gate.result["outcome"]=="win")
  end
end
