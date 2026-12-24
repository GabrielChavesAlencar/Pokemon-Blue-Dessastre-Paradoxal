# Los Platos uses an outdoor nurse and its native healer does not register the
# standard return point. Only an accepted real service can update this point.
module PaldeaBlackoutLosPlatosQA
  def heal(global:,map:,event:,id:,player:,confirm:,still_here:)
    x,y,dir=[$game_player&.x,$game_player&.y,$game_player&.direction]
    result=super
    return result unless result==:healed && PaldeaBlackoutTravelQA.owned? && global.equal?($PokemonGlobal) &&
      map.equal?($game_map) && map.map_id==8001 && id==3 && event && event.name=="Paldea: Los Platos nurse [QA]" &&
      [event.x,event.y]==[38,24] && [$game_player.x,$game_player.y,$game_player.direction]==[x,y,dir]
    candidate=[8001,x,y,dir]
    return result unless PaldeaBlackoutTravelQA.good?(candidate)
    PaldeaBlackoutTravelQA.write_center(global,candidate)
    Paldea02.note("BLACKOUT_QA_CENTER_NURSE #{candidate.join(',')}")
    result
  end
end
PaldeaOpeningLosPlatos.singleton_class.prepend(PaldeaBlackoutLosPlatosQA) if BlueKalosAndroidBoot.owned?
