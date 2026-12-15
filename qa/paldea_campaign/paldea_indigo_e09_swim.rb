# Native Paldea mount / Surf handling, only on the two signed E09 banks in Map8057.
module PaldeaIndigoE09Swim
  D=PaldeaIndigoUnderdepths
  MID=8057
  WET=387
  STEP={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze

  def self.controlled?(map,face)
    return false unless defined?(BLUE_PALDEA_E09_SWIM) && map && map.map_id==MID && face &&
      face.is_a?(Array) && face.length==2 && face.all? { |n| n.is_a?(Integer) }
    x,y=face
    map.valid?(x,y) && map.data[x,y,0]==WET && BLUE_PALDEA_E09_SWIM[:water].include?(face)
  end

  def self.allowed?(map,hero,face,global:,bag:,earned:,free:)
    return false unless earned && free && hero && controlled?(map,face) &&
      D::P.champion?(global,bag) && D.barrier_open?(:paradox,global)
    stance=[hero.x,hero.y]
    step=STEP[hero.direction]
    step && face==[stance[0]+step[0],stance[1]+step[1]] &&
      BLUE_PALDEA_E09_SWIM[:approaches].include?([stance,face])
  end

  def self.real_face
    return nil unless $game_player && $map_factory
    $map_factory.getFacingCoords($game_player.x,$game_player.y,$game_player.direction)
  end

  def self.launch
    map,hero,g,bag=$game_map,$game_player,$PokemonGlobal,$bag
    return false unless map && g && bag && hero && $game_temp && !@armed
    earned=defined?(PaldeaLegendsTrail) && PaldeaLegendsTrail.swim_receipt?(g)
    free=!g.surfing && !$game_temp.in_battle && !$game_temp.player_transferring &&
      hero.can_ride_vehicle_with_follower? && !map.metadata&.always_bicycle && hero.pbFacingTerrainTag.can_surf_freely
    face=real_face
    return false unless allowed?(map,hero,face,global:g,bag:bag,earned:earned,free:free)
    return false unless pbConfirmMessage("Usar a montaria para atravessar a água?")
    return false unless $game_map.equal?(map) && real_face==face && !g.surfing &&
      allowed?(map,hero,face,global:g,bag:bag,earned:earned,free:free)
    @armed=true
    begin
      pbStartSurfing
      arrived=[hero.x,hero.y]==face && g.surfing==true
      pbCancelVehicles unless arrived
      arrived
    ensure
      @armed=false
    end
  end

  def self.start_allowed?
    !controlled?($game_map,real_face) || @armed==true
  end

  module NativeAction
    private
    def pbSurf(*args,&block)
      q=PaldeaIndigoE09Swim
      return false if q.controlled?($game_map,q.real_face)
      super
    end
    def pbStartSurfing(*args,&block)
      return false unless PaldeaIndigoE09Swim.start_allowed?
      super
    end
  end
end

Object.prepend(PaldeaIndigoE09Swim::NativeAction) unless Object.ancestors.include?(PaldeaIndigoE09Swim::NativeAction)

if defined?(EventHandlers)
  EventHandlers.add(:on_player_interact,:paldea_indigo_e09_swim,
    proc { PaldeaIndigoE09Swim.launch if defined?(BLUE_PALDEA_E09_SWIM) &&
           PaldeaIndigoE09Swim.controlled?($game_map,PaldeaIndigoE09Swim.real_face) && !$PokemonGlobal&.surfing })
end
