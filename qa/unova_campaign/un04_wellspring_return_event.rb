# BW1, Route 3 aftermath; no rescued species or Pokémon ownership is inferred.
module BlueUnovaWellspringReturn
  ITEM=:HEALBALL
  QUANTITY=3
  STAND=[16,14].freeze
  REQUIRED=%w[DREAMYARD_MUNNA_RESCUED DREAMYARD_C_GEAR_DELIVERED ROUTE3_CHEREN_DEFEATED
              WELLSPRING_PLASMA_SINGLE_DEFEATED WELLSPRING_PLASMA_PARTNER_DEFEATED].freeze
  DONE="WELLSPRING_RETURN_COMPLETE".freeze

  def self.play
    return false if @playing || $DEBUG || !$game_map || $game_map.map_id!=4048 || !$game_player ||
      [$game_player.x,$game_player.y]!=STAND || $game_player.direction!=8 || !$bag
    state=BlueUnovaFennelCut.regional_state
    return false unless state && BlueRegions.local_achievements(state,"UNOVA").include?("TRIO")
    events=state.fetch("field_events")
    local=events.fetch("UNOVA",[])
    return false unless REQUIRED.all? { |name| local.include?(name) } && !local.include?(DONE)
    return false unless GameData::Item.exists?(ITEM)
    @playing=true
    begin
      return false unless $bag.add_all(ITEM,QUANTITY)
      events["UNOVA"]=local+[DONE]
      pbMessage("Bianca: O Cheren trouxe seu Pokémon de volta.")
      pbMessage("Menina: Obrigada! Fique com estas três Heal Balls.")
      true
    ensure
      @playing=false
    end
  end
end
