# Exact Hoenn visual seam only. No map, tileset, passability, encounter or save mutation.
module MapIDHoennLittlerootSeam
  TOWN=2000
  ROUTE=2001
  CONNECTION=[TOWN,0,0,ROUTE,0,20].freeze
  def self.bound?(map)
    return false unless map.map_id==TOWN && map.width==20 && map.height==20 &&
      map.metadata&.snap_edges && $game_map && [TOWN,ROUTE].include?($game_map.map_id)
    return false unless MapFactoryHelper.getMapDims(TOWN)==[20,20] &&
      MapFactoryHelper.getMapDims(ROUTE)==[20,20]
    rows=[]
    MapFactoryHelper.eachConnectionForMap(TOWN) { |c| rows<<c }
    rows==[CONNECTION]
  end
  def self.neighbor?(map)
    bound?(map) && !$game_map.equal?(map) && $game_map.map_id==ROUTE && $map_factory
  end
  def self.current?(map)
    bound?(map) && $game_map.equal?(map)
  end
  module Display
    def display_x=(value)
      return super unless MapIDHoennLittlerootSeam.neighbor?(self)
      return if @display_x==value
      @display_x=value
      $map_factory&.setMapsInRange
    end
    def display_y=(value)
      # Native map factory positions the neighbor in screen space. Clamping
      # it like a current map causes an incorrect overlay at the actual seam.
      if MapIDHoennLittlerootSeam.neighbor?(self)
        return if @display_y==value
        @display_y=value
        $map_factory&.setMapsInRange
        return
      end
      # For the current town, extend only its real north connection.
      # Other axes/edges and all other maps retain the native setters.
      return super unless value<0 && MapIDHoennLittlerootSeam.current?(self)
      return if @display_y==value
      @display_y=[value,-20*Game_Map::REAL_RES_Y].max
      $map_factory&.setMapsInRange
    end
  end
  def self.install
    return false unless defined?(Game_Map) && defined?(MapFactoryHelper)
    return false unless Game_Map.method_defined?(:display_x=) && Game_Map.method_defined?(:display_y=)
    Game_Map.prepend(Display) unless Game_Map.ancestors.include?(Display)
    true
  end
  module Boot
    def note(message,*args,**kwargs,&block)
      result=super
      if message.to_s.start_with?("PALDEA_FASTBOOT_FINISH") && MapIDHoennLittlerootSeam.install
        super("MAPID_HOENN_LITTLEROOT_SEAM_READY 2000N-2001S; visual offsets only")
      end
      result
    end
  end
end
Paldea02.singleton_class.prepend(MapIDHoennLittlerootSeam::Boot) if defined?(Paldea02)
