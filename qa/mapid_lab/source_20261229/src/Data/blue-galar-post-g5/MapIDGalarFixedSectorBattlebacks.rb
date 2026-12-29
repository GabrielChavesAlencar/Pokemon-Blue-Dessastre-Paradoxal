# Verified fixed-sector outdoor backdrop only. Never alter battle mechanics or global defaults.
module MapIDGalarFixedSectorBattlebacks
 extend self
 PINS={"Graphics/Battlebacks/field_bg.png"=>"c1e477212ef42dff06c80cd28537f9fa40e0e52cb23407847618719617e4ca6d","Graphics/Battlebacks/field_base0.png"=>"14d2b764fc968c681a1c40c2b3c4685ef78d5fa32682452b87744cd8dd42cf2b","Graphics/Battlebacks/field_base1.png"=>"67f8b83bd51159e889ffec669e8ae0986af37e43853742e5e5a03a366284a5ac","Graphics/Battlebacks/field_eve_bg.png"=>"c1b1b64d5b5f2345d2b5bf2367585f94ae0c3550094bdcdf48010a4ea4ede3b0","Graphics/Battlebacks/field_eve_base0.png"=>"3a0531402866ad5680f885819ec761eaeabc6a6d960fbc6e5136eeb44b9daff0","Graphics/Battlebacks/field_eve_base1.png"=>"883ac61e58aa250792771d4f39658dc75b7ea3e6d9371e9ddcf387726d6fabe2","Graphics/Battlebacks/field_night_bg.png"=>"86d1c36492ac59bb8bc4677564a229d93cf8441aa2a5f835239b736d96258826","Graphics/Battlebacks/field_night_base0.png"=>"e47270df35af582ad77a47e874b0ec67a16ecd1eddf83795d58f1eac398389f4","Graphics/Battlebacks/field_night_base1.png"=>"da546fa50cbfac85fd8add36bdea90f59e528219b82daa46ea009cff9d7bb843","Graphics/Battlebacks/field_message.png"=>"2f0ae738e2ba9c24f00bf85e1ce753dd5be230c36939171adc4fad38bdc86373","Graphics/Battlebacks/snow_bg.png"=>"5ea6eb8ef2981cbcd00630535f24251baf2cbb51482499dd0a59923d1f1d0007","Graphics/Battlebacks/snow_base0.png"=>"20d6ea03f663618818c7feef8bf5025740a80ab4b09eb9e473b09231a75af15d","Graphics/Battlebacks/snow_base1.png"=>"ac433c4273855432916003ff256a0e0354106298c98eec02765b2edcf28dd1d1","Graphics/Battlebacks/snow_eve_bg.png"=>"6253b56f9bca89d68528b7064de97864889eabc27bd2733bfde314fae405bbc4","Graphics/Battlebacks/snow_eve_base0.png"=>"7716c0bb85bb237edf8f265e2d2bcc4edd9d1e574ffb8ac6b33543050f524291","Graphics/Battlebacks/snow_eve_base1.png"=>"c814f4cfe2c87f50aaaa7d8d8d4c5acc4ebeb59ac9867a7efd4efa59f765d481","Graphics/Battlebacks/snow_night_bg.png"=>"f836bd184696751a99b7ae889d55b13ec4ace292469fbe79642f38298b74e238","Graphics/Battlebacks/snow_night_base0.png"=>"0b585522f65f3dd07a85df341032fa3178c0231ec4be35403ea6f4e111552505","Graphics/Battlebacks/snow_night_base1.png"=>"5b067b666f9ad4bdabcf845183b439b93de0bf7a839df2bd86a643a9ba986d91","Graphics/Battlebacks/snow_message.png"=>"2f0ae738e2ba9c24f00bf85e1ce753dd5be230c36939171adc4fad38bdc86373","Graphics/Battlebacks/desert_bg.png"=>"d4c9eb25c871feb96fb2ea895156e0c8541d347241e832ac0e6d7929c63e4bc3","Graphics/Battlebacks/desert_base0.png"=>"377df330d95252b7c5cba9004156d2963c6a2a8b6fa28290155248cfb10dd25f","Graphics/Battlebacks/desert_base1.png"=>"f6d5d7c6832c2a8d3f1c2cc54e92e5ff793cbb1b7cbbe1ede81ac3dbd839377b","Graphics/Battlebacks/desert_eve_bg.png"=>"82d50d361ae8f008df72afb53db541a65ed667a54aaba52989e3763170721fc7","Graphics/Battlebacks/desert_eve_base0.png"=>"c753f15bd25beac0f51069a1c5e42e587cfdcece98b1a979822f3884ec40d847","Graphics/Battlebacks/desert_eve_base1.png"=>"184266e7f6c4491f51fb6c31803900174b95283e7e028542fec80b44fc38f718","Graphics/Battlebacks/desert_night_bg.png"=>"221c5d6b184a5eb9c03cded0729cea3d0daa861427f39eb1a2c0309b42582a2f","Graphics/Battlebacks/desert_night_base0.png"=>"292e78ed0a4d1a3a2dcefdab54629db2afa827a8605499baa9180d2e4944c259","Graphics/Battlebacks/desert_night_base1.png"=>"8ee3a6b5d2f3e21b4f263b98cb4244cb1bbd8d4f84615f5f06fbece850903301","Graphics/Battlebacks/desert_message.png"=>"2f0ae738e2ba9c24f00bf85e1ce753dd5be230c36939171adc4fad38bdc86373"}.freeze
 MAPS=[7016,7018,7019].freeze
 GENERIC=%w[indoor1 field snow desert].freeze
 def installed?; @installed==true; end
 def last_selection; @last_selection; end
 def stem(mid,kind)
  return "desert" if mid==7016&&kind==:Sun
  return "snow" if [7018,7019].include?(mid)&&kind==:Snow
  return "field" if mid==7018&&kind==:None
  nil
 end
 def actor_seat(battle,map)
  return nil unless battle.wildBattle?&&defined?(MapIDGalarFirstActorOverlayRuntime)
  t=MapIDGalarFirstActorOverlayRuntime.instance_variable_get(:@actor)
  return nil unless t&&t[:busy]&&t[:map].equal?(map)&&map.events[t[:eid]].equal?(t[:event])&&t[:choice]
  id=t[:fixed_route_visible_id]||t[:batch03_id]
  return nil unless ["7016:68:visible_land","7018:88:visible_land","7019:90:visible_land","7018:86:visible_land"].include?(id)
  d=t[:choice][:identity];pk=battle.pbParty(1).first
  return nil unless pk&&pk.species_data.id==d&&battle.pbParty(1).size==1
  [t[:event].x,t[:event].y,t[:eid]]
 end
 # This is a visual seat witness, not a spawn-free query. The exact
 # authenticated actor/trainer may occupy its own authored dry tile.
 def visual_dry_seat?(map,seat)
  xy=seat[0,2];eid=seat[2];native=MapIDGalarSelectedEncounterRuntime
  return false unless map.valid?(*xy)&&!native.fishable?(map,xy)&&native.tag_number(map.terrain_tag(*xy))!=99
  owner=eid&&map.events[eid]
  occupants=map.events.values.select{|e|[e.x,e.y]==xy&&!e.instance_variable_get(:@erased)}
  occupants.all?{|e|owner&&e.equal?(owner)}
 end
 def apply(battle,explicit_before)
  @last_selection=nil
  return unless installed?&&!explicit_before&&!MapIDAllRegionalBattlebacks.explicit_override?
  return if defined?(BlueBattleLab)&&BlueBattleLab::ACTIVE
  return if battle.instance_variable_get(:@blue_lab_battle)
  return unless $game_map&&$game_player&&$game_temp&&$PokemonGlobal&&MAPS.include?($game_map.map_id)
  map=$game_map;mid=map.map_id
  return unless MapIDGalarEncounterBridge.region?&&MapIDGalarActiveFixedWeatherGate.allowed?(mid)&&MapIDGalarFixedRouteWeather.context?(mid)
  return unless map.metadata&&map.metadata.outdoor_map
  return unless battle.respond_to?(:wildBattle?)&&battle.respond_to?(:trainerBattle?)&&battle.respond_to?(:backdrop)&&battle.respond_to?(:backdropBase)
  return unless GENERIC.include?(battle.backdrop)
  configured=map.metadata.battle_background
  return if configured&&!configured.to_s.empty?&&!GENERIC.include?(configured.to_s)
  if battle.trainerBattle?
   seat=MapIDAllRegionalBattlebacks.authored_trainer_seat(map,battle)
   return unless seat
   source=:trainer_original_seat
  elsif battle.wildBattle?
   seat=actor_seat(battle,map)
   if seat
    source=:signed_visible_actor
   else
    return if MapIDAllRegionalBattlebacks.protected_battle?(battle)
    seat=[$game_player.x,$game_player.y,nil];source=:native_random_wild
   end
  else
   return
  end
  return if $PokemonGlobal.surfing||($PokemonGlobal.respond_to?(:diving)&&$PokemonGlobal.diving)
  kind=MapIDGalarFixedRouteWeather.classify(mid,seat[0],seat[1])
  return unless visual_dry_seat?(map,seat)
  if battle.wildBattle?
   return unless MapIDGalarFixedRouteWeather.classify(mid,$game_player.x,$game_player.y)==kind
  end
  dest=stem(mid,kind);return unless dest
  old_back=battle.backdrop;old_base=battle.backdropBase
  begin
   battle.backdrop=dest;battle.backdropBase=nil
   @last_selection={map:mid,seat:seat,source:source,kind:kind,backdrop:dest,previous:[old_back,old_base]}.freeze
  rescue StandardError
   battle.backdrop=old_back rescue nil;battle.backdropBase=old_base rescue nil
  end
 rescue StandardError,ScriptError
  nil
 end
 module Preparation
  def prepare_battle(battle)
   explicit=MapIDAllRegionalBattlebacks.explicit_override?
   result=super
   MapIDGalarFixedSectorBattlebacks.apply(battle,explicit)
   result
  end
 end
 def install!
  return true if installed?
  return false unless defined?(BattleCreationHelperMethods)&&BattleCreationHelperMethods.respond_to?(:prepare_battle,true)&&defined?(MapIDAllRegionalBattlebacks)&&MapIDAllRegionalBattlebacks.ready?&&MapIDGalarActiveFixedWeatherGate.active_fixed_maps==MAPS
  PINS.each{|rel,h|raise "fixed backdrop asset SHA #{rel}" unless MapIDGalarEncounterBridge.validate_file(rel,h)}
  BattleCreationHelperMethods.singleton_class.prepend(Preparation) unless BattleCreationHelperMethods.singleton_class.ancestors.include?(Preparation)
  @installed=true
 end
end
