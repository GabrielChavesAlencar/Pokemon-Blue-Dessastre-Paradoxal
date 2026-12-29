# Paldea-only movement and Koraidon presentation. Native vehicles own terrain/Jumps.
module MapIDPaldeaMount
  ART = "MapIDPaldeaKoraidonRide".freeze
  VALID_IDS = (8000..8999)
  def self.region?(map=$game_map)
    map && VALID_IDS.cover?(map.map_id)
  end
  def self.briefed?(global=$PokemonGlobal)
    return false unless global && defined?(PaldeaTreasureHunt)
    return true if PaldeaTreasureHunt.briefed?(global)
    o=PaldeaAcademyOrientation
    r=o.current(global)
    r[:staff]==true && r[:cafeteria]==true && o.eligible?(global,:director)
  rescue StandardError
    false
  end
  OUTDOOR_MAPS=((8000..8026).to_a+[8028,8033,8034,8036,8038,8039,8040,8092,8093,8112]).freeze
  def self.ride?
    region? && briefed? && OUTDOOR_MAPS.include?($game_map.map_id)
  end
  def self.swim?
    region? && defined?(PaldeaLegendsTrail) && $PokemonGlobal &&
      PaldeaLegendsTrail.swim_receipt?($PokemonGlobal)
  rescue StandardError
    false
  end
  def self.safe_water?(hero)
    return false unless swim? && $game_temp && $PokemonGlobal && !@launching &&
      !$game_temp.in_battle && !$game_temp.in_menu && !$game_temp.message_window_showing &&
      !$PokemonGlobal.surfing && !$PokemonGlobal.diving && !$game_temp.player_transferring &&
      !hero.moving? && !hero.jumping? && hero.can_ride_vehicle_with_follower?
    return false if $game_map.metadata&.always_bicycle || hero.pbTerrainTag.can_surf
    target=hero.pbFacingTerrainTag
    return false unless target.can_surf_freely && !target.waterfall && !target.waterfall_crest
    x,y=$map_factory.getFacingCoords(hero.x,hero.y,hero.direction)
    return false unless $game_map.valid?(x,y)
    return false if $game_map.events.values.any?{|e| e.at_coordinate?(x,y) && !e.through}
    # These special waters use their own authored entrance/receipt implementations.
    return false if defined?(PaldeaLeste2CanalSurfQA) &&
      PaldeaLeste2CanalSurfQA.scope?($game_map) &&
      PaldeaLeste2CanalSurfQA.related?([hero.x,hero.y],[x,y])
    return false if defined?(PaldeaBlueberryCoastalSwim) &&
      PaldeaBlueberryCoastalSwim.controlled_surface?($game_map,hero,$map_factory)
    true
  rescue StandardError
    false
  end
  def self.launch(hero)
    return false unless safe_water?(hero)
    @launching=true
    a=[hero.x,hero.y]
    begin
      hero.send(:pbStartSurfing)
      ok=$PokemonGlobal.surfing && [hero.x,hero.y]!=a
      hero.send(:pbCancelVehicles) if !ok && $PokemonGlobal.surfing
      ok
    ensure
      @launching=false
    end
  end
  def self.launching?; @launching==true && region?; end
  module Running
    def has_running_shoes
      MapIDPaldeaMount.region? || super
    end
  end
  module Hero
    def set_movement_type(type)
      super
      water=MapIDPaldeaMount.region? && [:surfing,:surfing_fast,:surfing_jumping,:surfing_stopped].include?(type)
      land=MapIDPaldeaMount.ride? && type==:running && !@move_route_forcing && !@bumping
      if water || land
        @character_name=MapIDPaldeaMount::ART
        @charsetData=nil
        self.move_speed=6 if land
      end
    end
    def refresh_charset
      super
      if MapIDPaldeaMount.region? && $PokemonGlobal&.surfing
        @character_name=MapIDPaldeaMount::ART
        @charsetData=nil
      end
    end
    def move_generic(dir,turn_enabled=true)
      if MapIDPaldeaMount.swim? && turn_enabled && !@move_route_forcing && [2,4,6,8].include?(dir) &&
         !pbMapInterpreterRunning? && !$PokemonGlobal.surfing && !$game_temp.encounter_triggered
        turn_generic(dir,true)
        return if MapIDPaldeaMount.launch(self)
      end
      super
    end
  end
  module FieldPolicy
    def field_allowed?(move,*args,&block)
      return true if move==:SURF && MapIDPaldeaMount.launching?
      super
    end
  end
  module Boot
    def note(msg)
      result=super
      MapIDPaldeaMount.bind! if msg.is_a?(String) && msg.start_with?("PALDEA_FASTBOOT_FINISH")
      result
    end
  end
  def self.bind!
    return true if @bound
    return false unless defined?(Player) && defined?(Game_Player) && defined?(BlueRegionalPolicy)
    Player.prepend(Running)
    Game_Player.prepend(Hero)
    BlueRegionalPolicy.singleton_class.prepend(FieldPolicy)
    @bound=true
    Paldea02.note("MAPID_PALDEA_MOUNT_READY")
    true
  end
  def self.install_boot!
    return false unless defined?(Paldea02)
    k=Paldea02.singleton_class
    k.prepend(Boot) unless k.ancestors.include?(Boot)
    bind!
    true
  end
end

