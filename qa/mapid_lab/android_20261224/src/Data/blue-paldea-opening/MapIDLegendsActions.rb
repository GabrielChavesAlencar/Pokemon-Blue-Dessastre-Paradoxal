# RPG Maker marks a blank graphic on open ground as an over-tile event.
# Legends interactions have an authored adjacent stance even on that ground.
module PaldeaLegendsTrail
  def self.facing_action?(map, event, hero)
    return false unless map && event && hero && event.trigger == 0 && @bindings
    @bindings.any? do |(quest, step), row|
      row[0] == map.map_id && row[1] == event.id &&
        owner?(quest, step, map, event, event.id, hero)
    end
  end

  module OwnedFacingActions
    def over_trigger?
      return false if PaldeaLegendsTrail.facing_action?(map, self, $game_player)
      super
    end
  end
end
Game_Event.prepend(PaldeaLegendsTrail::OwnedFacingActions)
