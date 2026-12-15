# Unova BW1 opening. Mounts only seven existing, authenticated Android map IDs.
module BluePocoUnovaOpening
  IDS=(4000..4006).to_a.freeze
  ROLE_START=261
  SPAWN=[4000,8,6,2].freeze
  AGENT=[[4002,14,21,2],[4002,14,22,8]].freeze
  DIR="Data/blue-unova-poco/"
  def self.ready?; @ready==true; end
  def self.mount_roles!
    original=$data_tilesets
    raise "Unova: native tilesets unavailable" unless original.is_a?(Array) &&
      original[213] && original[213].tileset_name=="BlueLab_UnovaOpening"
    if original.length==ROLE_START
      $data_tilesets=original+@roles
    elsif (original.length!=ROLE_START+@roles.length &&
          !(defined?(BluePocoDecadesGraphics) && BluePocoDecadesGraphics.suffix_owned?(original))) ||
          original[ROLE_START,@roles.length].map(&:tileset_name)!=@roles.map(&:tileset_name)
      raise "Unova: tileset ownership changed"
    end
  end
  module NativeMap
    def setup(map_id,*args)
      BluePocoUnovaOpening.mount_roles! if BluePocoUnovaOpening.ready? && BluePocoUnovaOpening::IDS.include?(map_id)
      super
    end
    def updateTileset(*args)
      BluePocoUnovaOpening.mount_roles! if BluePocoUnovaOpening.ready? && BluePocoUnovaOpening::IDS.include?(@map_id)
      super
    end
    private
    def load_data(path,*args)
      if BluePocoUnovaOpening.ready? && path.is_a?(String) && path.match?(/\AData\/Map400[0-6]\.rxdata\z/)
        return super(BluePocoUnovaOpening::DIR+File.basename(path),*args)
      end
      super
    end
  end
  module FirstMap
    def verified_spawn(region)
      return super unless region=="UNOVA"
      return nil unless BluePocoUnovaOpening.ready?
      # At the title screen $game_player and the field map don't exist.
      # Inspect the exact authored map and its preloaded role, no field probe.
      map=load_data(BluePocoUnovaOpening::DIR+"Map4000.rxdata")
      point=BluePocoUnovaOpening::SPAWN
      roles=BluePocoUnovaOpening.instance_variable_get(:@roles)
      i=map.tileset_id-BluePocoUnovaOpening::ROLE_START
      return nil unless i.between?(0,roles.length-1) && [map.width,map.height]==[18,13] &&
        map.events.values.none?{|ev| ev.x==point[1] && ev.y==point[2]}
      role=roles[i]
      tiles=(0...3).map{|z| map.data[point[1],point[2],z]}.reject{|tile| tile==0}
      return point.dup if !tiles.empty? && tiles.all?{|tile| (role.passages[tile]&15)!=15}
      nil
    rescue StandardError
      nil
    end
  end
  module Travel
    def unova_points
      return nil unless BluePocoUnovaOpening.ready? && installed? && $game_player && $PokemonGlobal
      index=load_data("Data/MapInfos.rxdata")
      meta=GameData::MapMetadata::DATA[4002]
      return nil unless BlueMapIDRegionalPrologue.exact_world?(index) &&
        index[4002]&.name==BlueRegionTravel::LAB_NUVEMA_NAME && meta && meta.outdoor_map && meta.real_name=="Nuvema Town"
      map=Game_Map.new
      map.instance_variable_set(:@blue_lab_terrain_probe,true)
      map.setup(4002)
      return nil unless [map.width,map.height]==[28,34]
      checks=BluePocoUnovaOpening::AGENT
      points=lab_terrain_pair(map,checks[0][1],checks[0][2],0)
      points==checks ? points : nil
    rescue StandardError
      nil
    end
  end
  module PhysicalStarter
    def check_in
      before=BlueMapIDLabRegionalStart.prologue_pending?("UNOVA")
      result=super
      if before && checked_in? && $player && $player.party.length==1
        mon=$player.party.first
        if BlueMapIDLabRegionalStart.record_prologue_starter!("UNOVA",mon)
          BlueMapIDLabRegionalStart.finish_prologue!("UNOVA")
        end
      end
      result
    end
  end
  def self.bind!(crypto)
    manifest=load_data(DIR+"Pins.rxdata")
    raise "Unova: invalid exact pins" unless manifest.is_a?(Hash) && manifest.length==40
    manifest.each do |path,dig|
      raise "Unova: unsafe candidate path" unless path.match?(/\A(?:Data|Graphics|Audio)\/[A-Za-z0-9_.\/-]+\z/) && !path.include?("..") &&
        File.file?(path) && !File.symlink?(path) && File.size(path)<3_000_000
      raise "Unova: exact bytes differ: #{path}" unless crypto.sha256(File.binread(path))==dig
    end
    @roles=load_data(DIR+"Roles.rxdata")
    raise "Unova: invalid slots" unless @roles.is_a?(Array) && @roles.length==7 &&
      @roles.map(&:id)==(ROLE_START...(ROLE_START+7)).to_a
    start=BlueMapIDLabRegionalStart
    ranges=start.const_get(:REGION_MAPS)
    partners=start.const_get(:PARTNERS)
    raise "Unova: start already defined" if ranges.key?("UNOVA") || partners.key?("UNOVA")
    load DIR+"CanalStory.rb" unless Object.const_defined?(:BlueUnovaOpeningStory,false)
    load DIR+"RasterAdapter.rb"
    start.send(:remove_const,:REGION_MAPS)
    start.const_set(:REGION_MAPS,ranges.merge("UNOVA"=>(4000...4007)).freeze)
    start.send(:remove_const,:PARTNERS)
    start.const_set(:PARTNERS,partners.merge("UNOVA"=>[:SNIVY,:TEPIG,:OSHAWOTT].freeze).freeze)
    BlueUnovaOpeningStory.singleton_class.prepend(PhysicalStarter)
    BlueMapIDRegionalPrologue.singleton_class.prepend(FirstMap)
    BlueRegionTravel.singleton_class.prepend(Travel)
    Game_Map.prepend(NativeMap)
    @ready=true
    true
  end
end
