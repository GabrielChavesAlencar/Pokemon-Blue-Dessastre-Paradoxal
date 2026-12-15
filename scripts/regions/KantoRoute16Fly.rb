# frozen_string_literal: true
# Independent Route 16 gift. Does not give a badge, teach a move or unlock
# Fly directly: native Kanto field policy still checks its own requirements.
module BlueKantoRoute16Fly
  ITEM = :HM02
  MOVE = :FLY
  CUT_ITEM = :HM01
  CUT = :CUT
  KEY = "kanto.route16.hm02.gift.v1".freeze

  def self.exact_hm?(item_db, id, move)
    return false unless item_db && item_db.exists?(id)
    item=item_db.get(id)
    item.id==id && item.move==move && item.is_HM? && item.consumable==false
  end

  def self.exact_owner?(map,event,player,expected)
    return false unless expected.is_a?(Array) && expected.size==5
    map_id, id, name, xy, stance = expected
    return false unless map && map.map_id==map_id && event && map.events[id].equal?(event) &&
                        event.name==name && [event.x,event.y]==xy && player
    at=[player.x,player.y]
    return false unless xy.zip(at).sum { |a,b| (a-b).abs }==1
    stance.nil? || stance==at
  end

  def self.cut_ready?(map:,event:,player:,expected:,state:,bag:,item_db:,badges:,field:)
    exact_owner?(map,event,player,expected) && state.is_a?(Hash) && state["current"]=="KANTO" &&
      badges.include?("CASCADE") && exact_hm?(item_db,CUT_ITEM,CUT) && bag && bag.has?(CUT_ITEM) &&
      field.call(CUT)==:allowed
  end

  def self.cut_allowed?(event_id,event,expected)
    return false unless defined?(BlueRegionalPolicy) && defined?(BlueRegions) &&
                        expected && expected[1]==event_id
    state=BlueRegionalPolicy.state
    return false unless state.is_a?(Hash) && state["current"]=="KANTO"
    return false unless exact_owner?($game_map,event,$game_player,expected)
    allowed=cut_ready?(map:$game_map,event:event,player:$game_player,expected:expected,state:state,
                       bag:$bag,item_db:GameData::Item,badges:BlueRegions.local_achievements(state,"KANTO"),
                       field:BlueRegionalPolicy.method(:field_result))
    pbMessage("Para cortar esta árvore, você precisa da Insígnia Cascade de Kanto, do HM01 e de um Pokémon compatível.") unless allowed
    allowed
  end

  def self.receive(map:, event:, player:, expected:, progress:, bag:, item_db:)
    return :closed unless exact_owner?(map,event,player,expected) && progress.is_a?(Hash)
    return :already_received if progress[KEY]==true
    return :unavailable unless bag && exact_hm?(item_db,ITEM,MOVE)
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
                          expected && expected[1]==event_id && defined?(BlueRegionalPolicy) &&
                          BlueRegionalPolicy.state&.fetch("current",nil)=="KANTO"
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
