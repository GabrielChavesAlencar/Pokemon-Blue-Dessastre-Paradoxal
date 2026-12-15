# frozen_string_literal: true
# Independent Route 16 gift. Does not give a badge, teach a move or unlock
# Fly directly: native Kanto field policy still checks its own requirements.
module BlueKantoRoute16Fly
  ITEM = :HM02
  MOVE = :FLY
  KEY = "kanto.route16.hm02.gift.v1".freeze

  def self.receive(map:, event:, player:, expected:, progress:, bag:, item_db:)
    return :closed unless expected.is_a?(Array) && expected.size==5 && progress.is_a?(Hash)
    map_id, id, name, xy, stance = expected
    return :closed unless map && map.map_id==map_id && event && map.events[id].equal?(event) &&
                          event.name==name && [event.x,event.y]==xy && [player.x,player.y]==stance
    return :closed unless xy.zip(stance).sum { |a,b| (a-b).abs }==1
    return :already_received if progress[KEY]==true
    return :unavailable unless bag && item_db.exists?(ITEM) && item_db.get(ITEM).move==MOVE
    return :already_owned if bag.has?(ITEM)
    return :bag_full unless bag.can_add?(ITEM,1)
    return :bag_full unless bag.add(ITEM,1)
    return :bag_full unless bag.has?(ITEM)
    progress[KEY]=true
    :received
  end

  # expected must come from the signed map staging output, not a common config.
  def self.on_interact(event_id, event, expected)
    return :closed unless defined?(BlueKantoPilot) && BlueKantoPilot.kanto_current? &&
                          expected && expected[1]==event_id
    result=receive(map:$game_map,event:event,player:$game_player,expected:expected,
                   progress:BlueKantoPilot.progress,bag:$bag,item_db:GameData::Item)
    case result
    when :received
      pbMessage("Você recebeu o HM02, Fly!")
    when :already_received,:already_owned
      pbMessage("Espero que Fly ajude na sua viagem!")
    when :bag_full
      pbMessage("Não há espaço na Bolsa. Volte quando puder guardar o HM02.")
    end
    result
  end
end
