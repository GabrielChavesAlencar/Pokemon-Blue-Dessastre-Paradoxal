# Scoped to the authenticated Coastal shore and island. Never grants Surf.
module PaldeaBlueberryCoastalSwim
  P=PaldeaBlueberryCampus
  F=P::F
  MID=8083
  def self.permitted?(kind,map,event,id,hero,global:,bag:,swim_earned:,facing:,free:)
    spots=defined?(BLUE_PALDEA_COASTAL_SWIM) ? BLUE_PALDEA_COASTAL_SWIM : {}
    row=spots[kind]
    return false unless row && map && hero && map.map_id==MID &&
      free && swim_earned && P.open?(global,bag) && P.state(global)[:step]==:member
    tile,stance,label=row
    [hero.x,hero.y]==stance && facing==tile && F.owner?(map,event,id,label)
  end

  def self.launch(id,event,kind)
    map=$game_map
    hero=$game_player
    return false unless map && hero && $game_temp && $PokemonGlobal && $bag && $map_factory
    earned=defined?(PaldeaLegendsTrail) && PaldeaLegendsTrail.swim_receipt?($PokemonGlobal)
    face=$map_factory.getFacingCoords(hero.x,hero.y,hero.direction)
    free=!$game_temp.in_battle && !$game_temp.player_transferring &&
      !$PokemonGlobal.surfing && hero.can_ride_vehicle_with_follower? &&
      !map.metadata&.always_bicycle && hero.pbFacingTerrainTag.can_surf_freely
    return false unless permitted?(kind,map,event,id,hero,global:$PokemonGlobal,bag:$bag,
                                  swim_earned:earned,facing:face,free:free)
    pbStartSurfing
    true
  end
end
