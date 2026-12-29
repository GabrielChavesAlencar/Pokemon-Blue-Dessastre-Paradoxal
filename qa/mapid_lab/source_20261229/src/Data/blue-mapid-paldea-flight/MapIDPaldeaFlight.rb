# Runtime flight rules. Mutable strings for native dialog.
# Local region flight; use existing verified outdoor landing anchors. No save migration.
module MapIDPaldeaFlight
  # id, arrival x, y, direction, label. Cabo Poco is the existing native travel
  # arrival; all remaining coordinates are the authored outdoor Center fronts.
  LANDINGS=[
    [8000,33,11,6,"Cabo Poco"],
    [8001,38,25,8,"Los Platos"],
    [8002,14,50,8,"Mesagoza"],
    [8003,20,24,8,"Cortondo"],
    [8004,10,30,6,"Artazon"],
    [8005,36,13,8,"Levincia"],
    [8006,19,40,6,"Cascarrafa"],
    [8007,44,19,6,"Porto Marinada"],
    [8008,17,22,6,"Zapapico"],
    [8009,20,35,8,"Medali"],
    [8010,21,25,8,"Alfornada"],
    [8011,22,25,8,"Montenevera"],
    [8018,47,14,6,"Provincia Oeste - Area Um"],
    [8026,26,35,6,"Provincia Norte - Area Tres"],
    [8039,40,27,6,"Passagem Dalizapa"],
    [8040,64,30,2,"Monte Glaseado"]
  ].each(&:freeze).freeze
  def self.note(msg)
    Paldea02.note(msg) if defined?(Paldea02) && Paldea02.respond_to?(:note)
  end
  def self.paldea_map?(id)
    id.is_a?(Integer) && id.between?(8000,8999)
  end
  def self.paldea?
    $game_map && paldea_map?($game_map.map_id)
  end
  def self.approved?(id)
    paldea_map?(id) && defined?(PaldeaIntegrated) && PaldeaIntegrated.approved?(id)
  end
  # The custom Paldea map banks do not populate native outdoor_map for
  # every map. The clean atlas and native map-owner dump identify these
  # actual exterior city/route/annex maps. Fail closed for interiors, mines,
  # placeholder maps, mixed League/cave areas and staged Team Star arenas.
  EXTERIOR_IDS=((8000..8014).to_a+(8017..8026).to_a+
    [8028,8034,8036,8038,8039,8040,8092,8093,8094,8096,8097,
     8111,8112,8113,8114,8115,8116,8117,8118,8120,
     8130,8131,8132,8133,8134,8135,8140,8141]).freeze
  def self.outdoor?(id)
    EXTERIOR_IDS.include?(id)
  end
  def self.origin?
    paldea? && outdoor?($game_map.map_id) &&
      $PokemonGlobal && $game_player && $game_temp &&
      !$game_temp.in_battle && !$game_temp.player_transferring
  end
  def self.visited?(id)
    v=$PokemonGlobal && $PokemonGlobal.visitedMaps
    !!(v && v[id])
  end
  def self.valid_row?(row)
    id,x,y,dir=row
    approved?(id) && outdoor?(id) && visited?(id) &&
      defined?(PaldeaBlackoutTravelQA) && PaldeaBlackoutTravelQA.good?([id,x,y,dir])
  end
  def self.destinations
    return [] unless origin?
    LANDINGS.select{|row|valid_row?(row)}
  end
  def self.destination_row(target)
    return nil unless target.is_a?(Array) && target.length==3 &&
      target.all?{|x|x.is_a?(Integer)}
    destinations.find{|row|row[0,3]==target}
  end
  def self.can_use?(show=false)
    return true if origin? && !destinations.empty?
    pbMessage(origin? ? "Visite um ponto de viagem de Paldea primeiro." : "Use Fly em uma area externa de Paldea.") if show
    false
  end
  def self.choose
    return nil unless can_use?(true)
    rows=destinations
    labels=rows.map{|row|row[4].dup} + ["Cancelar"]
    index=pbMessage("Para onde quer voar em Paldea?",labels,labels.size)
    return nil unless index.is_a?(Integer) && index.between?(0,rows.length-1)
    target=rows[index][0,3]
    destination_row(target) ? target : nil
  end
  def self.fly(target=nil)
    row=destination_row(target)
    if !row
      $game_temp.fly_destination=nil if $game_temp
      yield if block_given?
      return false
    end
    unless $scene.is_a?(Scene_Map)
      $game_temp.fly_destination=nil if $game_temp
      yield if block_given?
      return false
    end
    from=$game_map.map_id
    begin
      # Same native transfer sequence as Fly/quick travel, without a Pokemon,
      # badge/HM, PP use or any artificial visit/quest writes.
      pbFadeOutIn do
        $game_temp.player_new_map_id,$game_temp.player_new_x,$game_temp.player_new_y,$game_temp.player_new_direction=row[0,4]
        $game_temp.fly_destination=nil
        if respond_to?(:pbCancelVehicles,true)
          pbCancelVehicles
        else
          pbDismountBike
        end
        $scene.transfer_player
        $game_map.autoplay
        $game_map.refresh
        yield if block_given?
        pbWait(0.25)
      end
      pbEraseEscapePoint
      reached=[$game_map.map_id,$game_player.x,$game_player.y]==row[0,3]
      note("MAPID_PALDEA_FLY_TRIP from=#{from} target=#{row[0,3].join(',')} reached=#{reached}")
      reached
    ensure
      $game_temp.fly_destination=nil if $game_temp
    end
  end
  # Override only FLY and only while the actual current map is in Paldea.
  module RegionalPolicy
    def field_result(move,selected=nil)
      return super unless move.to_s.upcase.to_sym==:FLY && MapIDPaldeaFlight.paldea?
      MapIDPaldeaFlight.origin? ? :allowed : :tool
    end
    def field_allowed?(move,showmsg=true,selected=nil)
      return super unless move.to_s.upcase.to_sym==:FLY && MapIDPaldeaFlight.paldea?
      MapIDPaldeaFlight.can_use?(showmsg)
    end
  end
  module HiddenMoves
    def triggerCanUseMove(move,pkmn,showmsg)
      return super unless move.to_s.upcase.to_sym==:FLY && MapIDPaldeaFlight.paldea?
      MapIDPaldeaFlight.can_use?(showmsg)
    end
    def triggerUseMove(move,pkmn)
      return super unless move.to_s.upcase.to_sym==:FLY && MapIDPaldeaFlight.paldea?
      MapIDPaldeaFlight.fly($game_temp.fly_destination)
    end
  end
  module FieldMethods
    def pbCanFly?(pokemon=nil,show_messages=false)
      return super unless MapIDPaldeaFlight.paldea?
      MapIDPaldeaFlight.can_use?(show_messages)
    end
    def pbFlyToNewLocation(pokemon=nil,move=:FLY,&block)
      if move.to_s.upcase.to_sym==:FLY && MapIDPaldeaFlight.paldea?
        return MapIDPaldeaFlight.fly($game_temp.fly_destination,&block)
      end
      target=$game_temp && $game_temp.fly_destination
      if move.to_s.upcase.to_sym==:FLY && target.is_a?(Array) &&
          MapIDPaldeaFlight.paldea_map?(target[0])
        $game_temp.fly_destination=nil
        block.call if block
        return false
      end
      super
    end
    def pbFly(*args,&block)
      return super unless MapIDPaldeaFlight.paldea?
      target=MapIDPaldeaFlight.choose
      return false unless target
      $game_temp.fly_destination=target
      MapIDPaldeaFlight.fly(target,&block)
    end
  end
  module RegionScreen
    def pbStartFlyScreen(*args,**kwargs,&block)
      return super unless MapIDPaldeaFlight.paldea?
      MapIDPaldeaFlight.choose
    end
  end
  def self.install!
    return true if @installed
    return false unless defined?(BlueRegionalPolicy) && defined?(HiddenMoveHandlers) &&
      defined?(PokemonRegionMapScreen) && defined?(MenuHandlers)
    BlueRegionalPolicy.singleton_class.prepend(RegionalPolicy)
    HiddenMoveHandlers.singleton_class.prepend(HiddenMoves)
    Object.prepend(FieldMethods)
    PokemonRegionMapScreen.prepend(RegionScreen)
    MenuHandlers.add(:pause_menu,:mapid_paldea_fly,{
      "name"=>"Fly (Paldea)", "order"=>25,
      "condition"=>proc{|*_|MapIDPaldeaFlight.paldea? && MapIDPaldeaFlight.origin?},
      "effect"=>proc do |menu|
        menu.pbHideMenu
        target=MapIDPaldeaFlight.choose
        if !target || !MapIDPaldeaFlight.destination_row(target)
          menu.pbShowMenu
          menu.pbRefresh
          next false
        end
        menu.pbEndScene
        $game_temp.in_menu=false
        $game_temp.fly_destination=target
        MapIDPaldeaFlight.fly(target)
        true
      end
    })
    @installed=true
    note("MAPID_PALDEA_FLY_READY destinations=#{LANDINGS.size}")
    true
  end
  module Boot
    def note(msg)
      result=super
      if msg.is_a?(String) && msg.start_with?("PALDEA_FASTBOOT_FINISH")
        warn("MAPID_PALDEA_FLY_REFUSED") unless MapIDPaldeaFlight.install!
      end
      result
    end
  end
  def self.install_boot!
    if defined?(Paldea02)
      Paldea02.singleton_class.prepend(Boot) unless Paldea02.singleton_class.ancestors.include?(Boot)
    end
  end
end

