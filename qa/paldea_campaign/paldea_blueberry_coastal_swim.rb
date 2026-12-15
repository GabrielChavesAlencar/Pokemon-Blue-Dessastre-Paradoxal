# Scoped to the authenticated Coastal shore and island. Never grants Surf.
module PaldeaBlueberryCoastalSwim
  P=PaldeaBlueberryCampus
  F=P::F
  MID=8083
  TILE=387

  def self.controlled_surface?(map,hero,factory)
    return false unless defined?(BLUE_PALDEA_COASTAL_SWIM) && map && hero &&
                        factory && map.map_id==MID
    x,y=factory.getFacingCoords(hero.x,hero.y,hero.direction)
    x.is_a?(Integer) && y.is_a?(Integer) && map.valid?(x,y) && map.data[x,y,0]==TILE
  end

  def self.native_launch_allowed?
    !controlled_surface?($game_map,$game_player,$map_factory) || @launch_armed==true
  end

  # Vanilla Surf (including invocation via a different region's badge or move)
  # must not open this exact owned water tile ahead of its actual Titan receipt.
  module ScopedEngineLaunch
    private

    def pbSurf(*args,&block)
      return false if PaldeaBlueberryCoastalSwim.controlled_surface?($game_map,$game_player,$map_factory)
      super
    end

    def pbStartSurfing(*args,&block)
      return false unless PaldeaBlueberryCoastalSwim.native_launch_allowed?
      super
    end
  end
  def self.permitted?(kind,map,event,id,hero,global:,bag:,swim_earned:,facing:,free:)
    spots=defined?(BLUE_PALDEA_COASTAL_SWIM) ? BLUE_PALDEA_COASTAL_SWIM : {}
    row=spots[kind]
    if kind==:court_bank && defined?(BLUE_PALDEA_COASTAL_SWIM_CLIMB_BANK)
      row=BLUE_PALDEA_COASTAL_SWIM_CLIMB_BANK
    end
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
    return false if @launch_armed || !controlled_surface?(map,hero,$map_factory)
    @launch_armed=true
    begin
      pbStartSurfing
    ensure
      @launch_armed=false
    end
    true
  end
end
Object.prepend(PaldeaBlueberryCoastalSwim::ScopedEngineLaunch) unless
  Object.ancestors.include?(PaldeaBlueberryCoastalSwim::ScopedEngineLaunch)
