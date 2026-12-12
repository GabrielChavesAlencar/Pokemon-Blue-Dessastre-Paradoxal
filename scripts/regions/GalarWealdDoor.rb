# Galar early Weald transfer policy. It does not mount events or grant story state.
module BlueGalarWealdDoor
  extend self

  POSTWICK = :postwick
  WEALD = :weald
  EID = 7022
  PAIR = {
    POSTWICK => {map: 7000, stand: [1,30].freeze, cap: [0,30].freeze, face: 4,
                 name: "GALAR_WEALD_A_FROM_POSTWICK".freeze, destination: [0,7022,48,66,4,0].freeze}.freeze,
    WEALD => {map: 7022, stand: [48,66].freeze, cap: [49,66].freeze, face: 6,
              name: "GALAR_WEALD_A_FROM_WEALD".freeze, destination: [0,7000,1,30,6,0].freeze}.freeze
  }.freeze

  def allowed?(interpreter, side)
    contact?(interpreter, side) && legitimate_visit?(side)
  end

  def contact?(interpreter, side)
    door=PAIR[side]
    return false unless door && interpreter && $game_system && interpreter.equal?($game_system.map_interpreter) &&
      interpreter.running? && $game_map && $game_map.map_id==door[:map] && $game_player &&
      [$game_player.x,$game_player.y]==door[:stand] && $game_player.direction==door[:face]
    event=$game_map.events[EID]
    !!(event && event.equal?(interpreter.get_self) && event.name==door[:name] &&
       event.trigger==0 && [event.x,event.y]==door[:cap])
  end

  def legitimate_visit?(side)
    return false unless defined?(BlueGalarFirstHopBattle) && defined?(BlueGalarApprovedOpening)
    battle=BlueGalarFirstHopBattle.completion_receipt
    starter=BlueGalarApprovedOpening.starter_receipt
    return false unless battle && starter && $player &&
      battle[:owner_id]==$player.id && starter[:owner_id]==$player.id &&
      battle[:starter_personal_id]==starter[:personal_id] && [1,2,5].include?(battle[:decision]) &&
      defined?(BlueRegions) && BlueRegions.snapshot&.fetch("current",nil)=="GALAR"
    # A legal Hop loss can enable the chase when the original starter is able
    # again. Return is deliberately available even if all party members faint.
    return true if side==WEALD
    side==POSTWICK && BlueGalarApprovedOpening.starter_in_current_party? &&
      $player.party.any?{|mon| mon.personalID==starter[:personal_id] && mon.able?}
  end
end
