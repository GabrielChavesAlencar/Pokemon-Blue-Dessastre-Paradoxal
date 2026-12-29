
# The exact Casseroya clean raster water components are listed below. 926 new
# cells from prior blocked role 384, color 77/143/164 with >=14/16 8px subcell
# averages within the tight source palette, all 16 blue. No events within 2
# Manhattan tiles, no borders (two-cell margin), no mixed art. Each component
# has at least one neighboring dry tile. Existing water role 386 retained.
module MapIDPaldeaLakeWater
  MID=8036
  SHAPE=[115,58].freeze
  ROWS=[[15, 30, 38], [16, 10, 20], [16, 27, 40], [17, 8, 23], [17, 25, 42], [18, 7, 49], [19, 7, 51], [20, 7, 52], [21, 7, 19], [21, 25, 53], [22, 7, 18], [22, 26, 54], [22, 56, 65], [23, 7, 17], [23, 27, 33], [23, 42, 68], [24, 9, 17], [24, 26, 32], [24, 43, 68], [25, 10, 17], [25, 25, 31], [25, 44, 69], [26, 11, 17], [26, 24, 30], [26, 45, 69], [27, 11, 14], [27, 19, 29], [27, 45, 70], [28, 11, 14], [28, 19, 29], [28, 46, 51], [28, 56, 70], [29, 12, 14], [29, 20, 29], [29, 61, 70], [30, 12, 15], [30, 18, 29], [30, 61, 70], [31, 12, 30], [31, 61, 70], [32, 12, 30], [32, 61, 70], [33, 12, 30], [33, 61, 70], [34, 12, 19], [34, 25, 30], [34, 61, 70], [35, 11, 18], [35, 26, 30], [35, 61, 67], [36, 11, 17], [36, 27, 30], [36, 61, 62], [36, 66, 67], [37, 11, 17], [37, 26, 30], [37, 61, 62], [37, 66, 72], [38, 11, 17], [38, 25, 30], [38, 62, 62], [38, 66, 76], [39, 12, 18], [39, 25, 30], [39, 61, 71], [39, 73, 80], [40, 12, 30], [40, 61, 61], [40, 63, 63], [40, 67, 67], [40, 74, 80], [41, 13, 30], [41, 61, 61], [41, 78, 80], [42, 15, 30], [43, 24, 30], [44, 25, 30], [49, 37, 40], [50, 32, 32], [50, 34, 38], [51, 22, 22], [51, 29, 35], [52, 20, 22], [52, 29, 31], [53, 19, 21], [54, 17, 20], [55, 17, 19]].map(&:freeze).freeze
  def self.map?(m)
    m && m.map_id==MID && [m.width,m.height]==SHAPE &&
      m.tileset_name=="PaldeaApprovedGeometry8036"
  end
  def self.cell?(m,x,y)
    map?(m) && @cells && @cells.key?([x,y])
  end
  def self.apply(m)
    return false unless map?(m)
    raw=m.instance_variable_get(:@map)
    return false unless raw.is_a?(RPG::Map) && m.passages[386]==0 &&
      GameData::TerrainTag.try_get(m.terrain_tags[386])&.can_surf_freely
    # fail closed if story/another patch changed any target, or new event uses it
    all=ROWS.flat_map{|y,l,h|(l..h).map{|x|[x,y]}}
    valid=all.select do |x,y|
      [384,386].include?(raw.data[x,y,0]) &&
        raw.data[x,y,1]==0 && raw.data[x,y,2]==0 &&
        m.events.values.none?{|e|(e.x-x).abs+(e.y-y).abs<=2}
    end
    # Keep any dynamically occupied tile unchanged; never move a trainer/item.
    changed=0
    valid.each do |x,y|
      if raw.data[x,y,0]==384
        raw.data[x,y,0]=386
        changed+=1
      end
    end
    @cells=valid.to_h{|xy|[xy,true]}
    Paldea02.note("MAPID_PALDEA_LAKE_WATER map=#{MID} added=#{changed} verified=#{valid.size}/#{all.size}")
    true
  end
  module Setup
    def setup(id,*args,**kw,&block)
      r=super
      MapIDPaldeaLakeWater.apply(self)
      r
    end
  end
  module Cache
    def load_map(*args,**kw,&block)
      result=super
      $map_factory&.maps&.each{|m|MapIDPaldeaLakeWater.apply(m)}
      result
    end
  end
  module Guard
    def passable?(x,y,d,event=nil)
      if MapIDPaldeaLakeWater.cell?(self,x,y)
        return false unless event && event.equal?($game_player) && $PokemonGlobal&.surfing &&
          MapIDPaldeaMount.swim?
      end
      super
    end
    def passableStrict?(x,y,d,event=nil)
      if MapIDPaldeaLakeWater.cell?(self,x,y)
        return false unless event && event.equal?($game_player) && $PokemonGlobal&.surfing &&
          MapIDPaldeaMount.swim?
      end
      super
    end
  end
  def self.bind!
    return true if @bound
    return false unless defined?(Game_Map) && defined?(MapIDPaldeaMount)
    Game_Map.prepend(Setup)
    Game_Map.prepend(Guard)
    Game.singleton_class.prepend(Cache)
    $map_factory&.maps&.each{|m|apply(m)}
    @bound=true
    Paldea02.note("MAPID_PALDEA_LAKE_WATER_READY cells=#{ROWS.sum{|_,l,h|h-l+1}}")
    true
  end
  module Boot
    def note(msg)
      result=super
      MapIDPaldeaLakeWater.bind! if msg.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
      result
    end
  end
  def self.install_boot!
    return false unless defined?(Paldea02)
    Paldea02.singleton_class.prepend(Boot)
    true
  end
end

