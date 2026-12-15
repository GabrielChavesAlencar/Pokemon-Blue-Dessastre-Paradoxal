# Presentation-only MapID atlas isolation. The field Fly guard owns travel and leases.
module BlueMapIDRegionalAtlas
  NAMES={
    "DECADES"=>["beatha","decades"],"KANTO"=>["kanto"],"JOHTO"=>["johto"],
    "HOENN"=>["hoenn"],"SINNOH"=>["sinnoh"],"UNOVA"=>["unova"],
    "KALOS"=>["kalos"],"ALOLA"=>["alola"],"GALAR"=>["galar"],
    "PALDEA"=>["paldea","kitakami","blueberry academy","terarium"],"HISUI"=>["hisui"]
  }.transform_values(&:freeze).freeze
  FOLDER="Graphics/UI/Town Map/".freeze
  EMPTY_INDEX=2_147_483_647
  EMPTY_FILE="__blue_mapid_no_atlas__".freeze
  State=Struct.new(:owner,:map_id,:position,:index,:town,:asset,:session)
  Metadata=Struct.new(:town_map_position,:town_map_size)
  NoAtlas=Struct.new(:filename,:name,:point)
  EMPTY_RECORD=NoAtlas.new(EMPTY_FILE,"",[].freeze).freeze

  def self.managed?
    defined?(BlueMapIDLocalFly) && BlueMapIDLocalFly.respond_to?(:owner) &&
      BlueMapIDLocalFly.respond_to?(:current_region)
  end

  def self.local?(mid,owner)
    owner && mid.is_a?(Integer) && BlueMapIDLocalFly.owner(mid)==owner
  end

  def self.current
    managed? ? BlueMapIDLocalFly.current_region : nil
  end

  def self.name_key(name);name.to_s.downcase.strip.gsub(/[[:space:]]+/," ");end
  def self.known_owner(record)
    return nil unless record && record.respond_to?(:real_name)
    name=name_key(record.real_name)
    NAMES.keys.find { |k| NAMES[k].include?(name) }
  end

  def self.position(mid,owner)
    return nil unless local?(mid,owner)
    visited={}
    index=nil
    while local?(mid,owner) && !visited[mid]
      visited[mid]=true
      data=GameData::MapMetadata.try_get(mid)
      point=data&.town_map_position
      if point
        return nil unless point.is_a?(Array) && point.length==3 && point.all? { |v| v.is_a?(Integer) && v>=0 }
        native=GameData::TownMap.try_get(point[0])
        return known_owner(native)==owner ? point.dup.freeze : nil
      end
      index ||= load_data("Data/MapInfos.rxdata")
      mid=index[mid]&.parent_id
    end
    nil
  rescue Errno::ENOENT,TypeError,ArgumentError
    nil
  end

  def self.asset(town,owner,resolver)
    filename=town.filename
    return nil unless filename.is_a?(String) && filename.match?(/\A[A-Za-z0-9 _-]{1,130}(?:\.png)?\z/i)
    key=filename.downcase.delete_suffix(".png")
    cross=false
    GameData::TownMap.each do |other|
      next if other.equal?(town)
      next unless other.filename.to_s.downcase.delete_suffix(".png")==key
      cross=true unless known_owner(other)==owner
    end
    return nil if cross
    paths=[FOLDER+"Regions/"+filename,FOLDER+filename]
    paths.find { |path| resolver.call(path) }
  end

  def self.session
    return BlueMapIDLocalFly.context&.last(2) if BlueMapIDLocalFly.respond_to?(:context)
    [$game_map]
  end

  def self.build(resolver)
    owner=current
    return nil unless owner && $game_map && local?($game_map.map_id,owner)
    mid=$game_map.map_id
    point=position(mid,owner)
    return nil unless point
    town=GameData::TownMap.try_get(point[0])
    actual=town && asset(town,owner,resolver)
    return nil unless actual
    stamp=session
    return nil unless stamp
    State.new(owner,mid,point,point[0],town,actual,stamp.freeze).freeze
  end

  def self.live?(s)
    return false unless s && $game_map && current==s.owner && $game_map.map_id==s.map_id && local?(s.map_id,s.owner)
    stamp=session
    stamp && stamp[0].equal?(s.session[0]) && stamp[1]==s.session[1]
  end

  def self.point_for(s,mid)
    return nil unless live?(s)
    point=position(mid,s.owner)
    point if point && point[0]==s.index
  end

  def self.notice
    pbMessage(_INTL("O mapa desta região ainda não está disponível. Use o Agente Regional para viajar entre regiões."))
    nil
  end

  def self.same_atlas?(s,point)
    live?(s) && point && point[0]==s.index
  end

  def self.with_context(scene,mode,s,blanks=[])
    previous=@context
    @context=[scene,mode,s,blanks]
    yield
  ensure
    @context=previous
  end
  def self.context;@context;end

  # A per-call neutral sprite lets the rest of the Dex open (no foreign map file).
  # The dummy record is never inserted in TownMap::DATA or written to disk.
  module ScopedTownRecord
    def get(id)
      c=BlueMapIDRegionalAtlas.context
      return EMPTY_RECORD if c && c[1]==:dex && !c[2] && id==EMPTY_INDEX
      super
    end
  end

  module ScopedBitmap
    def setBitmap(file,*rest)
      c=BlueMapIDRegionalAtlas.context
      if c && [:dex,:town,:metadata].include?(c[1]) && file.is_a?(String) && file.start_with?(FOLDER)
        s=c[2]
        if !s && c[1]==:dex && file.end_with?("/"+EMPTY_FILE)
          bitmap=Bitmap.new(1,1)
          c[3]<<bitmap
          self.bitmap=bitmap
          return nil
        end
        if s && [FOLDER+s.town.filename,FOLDER+"Regions/"+s.town.filename].include?(file)
          return super(s.asset,*rest)
        end
      end
      super
    end
  end

  module ScopedMetadata
    def metadata
      c=BlueMapIDRegionalAtlas.context
      s=c && c[2]
      if s && c[1]==:metadata && map_id==s.map_id
        raw=super
        size=raw&.town_map_position==s.position ? raw.town_map_size : nil
        return Metadata.new(s.position.dup,size)
      end
      super
    end
  end

  module ScopedDexMetadata
    def try_get(mid)
      raw=super
      c=BlueMapIDRegionalAtlas.context
      return raw unless c && c[1]==:encounters && defined?(BluePaldeaPokedexProjection) &&
        BluePaldeaPokedexProjection.active?(c[2])
      BluePaldeaPokedexProjection.marker_metadata(mid,raw,c[2])
    end
  end

  module ScopedEncounters
    def each_of_version(version,*args,&block)
      c=BlueMapIDRegionalAtlas.context
      return super unless c && c[1]==:encounters && block
      s=c[2]
      if defined?(BluePaldeaPokedexProjection) && BluePaldeaPokedexProjection.active?(s)
        rows=[]
        result=super(version,*args) { |row| rows << row if BlueMapIDRegionalAtlas.point_for(s,row.map) }
        BluePaldeaPokedexProjection.rows(s,c[0],version,rows).each(&block)
        return result
      end
      super(version,*args) { |row| block.call(row) if BlueMapIDRegionalAtlas.point_for(s,row.map) }
    end
  end

  module Town
    def pbStartScene(editor=false,fly=false)
      return super unless BlueMapIDRegionalAtlas.managed?
      @blue_region_view=BlueMapIDRegionalAtlas.build(method(:pbResolveBitmap))
      @blue_atlas_blocked=!@blue_region_view || editor
      @blue_atlas_armed=false
      # Opening selection deliberately does not invoke any field eligibility API.
      BlueMapIDLocalFly.invalidate if fly && BlueMapIDLocalFly.respond_to?(:invalidate)
      if @blue_atlas_blocked
        BlueMapIDRegionalAtlas.notice
        return false
      end
      @region=@blue_region_view.index
      @regionName=nil;@regionFile=nil;@regionData=nil;@avRegions=nil;@playerPos=nil
      result=BlueMapIDRegionalAtlas.with_context(self,:town,@blue_region_view) do
        # Vanilla's startScene reads Game_Map#metadata; ARM's exact start is
        # overridden below before it can use native region-0 defaults.
        if defined?(ARMSettings) && respond_to?(:getMapObject,true)
          super(editor,fly)
        else
          BlueMapIDRegionalAtlas.with_context(self,:metadata,@blue_region_view) {super(editor,fly)}
        end
      end
      @blue_atlas_armed=(result!=false)
      result
    end

    def getPlayerPosition
      return super unless @blue_region_view
      s=@blue_region_view
      @playerPos=s.position.dup
      @region=s.index
      @map=s.town
      @mapMetadata=$game_map.metadata || GameData::MapMetadata.new(id:s.map_id)
      @mapX,@mapY=@playerPos[1],@playerPos[2]
      # Don't apply native cross-region FakeRegionLocations aliases.
      native_size=@mapMetadata.town_map_size
      if native_size && @mapMetadata.town_map_position==s.position && native_size[0].is_a?(Integer) &&
         native_size[0]>0 && native_size[1].respond_to?(:length) && $game_player
        width=native_size[0]
        height=(native_size[1].length.to_f/width).ceil
        @mapX+=($game_player.x*width/$game_map.width).floor if width>1
        @mapY+=($game_player.y*height/$game_map.height).floor if height>1
      end
      @blue_cursor_grid=[@mapX,@mapY]
      @map
    end

    def getAvailableRegions
      return super unless BlueMapIDRegionalAtlas.managed?
      s=@blue_region_view || BlueMapIDRegionalAtlas.build(method(:pbResolveBitmap))
      @avRegions=BlueMapIDRegionalAtlas.live?(s) ? [[s.town.name,s.index]] : []
    end

    def getTimeOfDay
      return super unless @blue_region_view
      @blue_region_view.asset
    end

    def addBackgroundAndRegionSprite
      if @blue_region_view
        @regionData=nil
        @regionFile=@blue_region_view.town.filename
        # ARM can adjust both cursor coordinates for connected atlases.
        @mapX,@mapY=@blue_cursor_grid if @blue_cursor_grid
        getAvailableRegions
      end
      super
    end

    def switchRegionMap(*)
      return if BlueMapIDRegionalAtlas.managed?
      super
    end
    def changeRegionOnMapPosition(*)
      return if BlueMapIDRegionalAtlas.managed?
      super
    end
    def checkConnectedRegions
      return getAvailableRegions if BlueMapIDRegionalAtlas.managed?
      super
    end
    def canFlyOtherRegion(*)
      return false if BlueMapIDRegionalAtlas.managed?
      super
    end

    def blue_fly_visible?(point)
      BlueMapIDRegionalAtlas.live?(@blue_region_view) &&
        point.is_a?(Array) && [3,4].include?(point.length) && !!BlueMapIDLocalFly.visible(point.first(3)) &&
        !!BlueMapIDRegionalAtlas.point_for(@blue_region_view,point[0])
    end

    # ARM builds icon data from mapInfo before drawing. Filter local, visited
    # entries at the same source used by Quick Fly and route names.
    def getFlyIconPositions
      if @blue_region_view && @mapInfo
        @mapInfo.each_value do |row|
          row[:positions].each do |position|
            spot=position[:flyspot]
            next unless spot.is_a?(Hash) && !spot.empty?
            pts=spot.values_at(:map,:x,:y)
            position[:flyspot]={} unless (row[:region].nil? || row[:region]==@blue_region_view.index) &&
              blue_fly_visible?(pts) && BlueMapIDRegionalAtlas.point_for(@blue_region_view,pts[0]) &&
              GameData::MapMetadata.try_get(pts[0])&.town_map_position
          end
        end
      end
      super
    end

    def getFlyLocations
      rows=super
      return rows unless @blue_region_view
      rows.select do |row|
        spot=row[:flyspot]
        spot.is_a?(Hash) && blue_fly_visible?(spot.values_at(:map,:x,:y))
      end
    end

    def getFlyLocationAndConfirm(*args,&block)
      return super unless @blue_region_view
      point=pbGetHealingSpot(@mapX,@mapY)
      return false unless blue_fly_visible?(point) && super(*args,&block)
      actual=@healspot
      return false unless blue_fly_visible?(actual) && actual.first(3)==point.first(3)
      return false unless BlueMapIDLocalFly.selection(actual.first(3))
      @healspot=actual.first(3)
      true
    end

    def pbMapScene(*args,&block)
      return nil if @blue_atlas_blocked
      return super unless @blue_region_view
      @blue_atlas_monitor=true
      catch(:blue_mapid_atlas_closed) {super(*args,&block)}
    ensure
      @blue_atlas_monitor=false
    end

    def pbUpdate(*args,&block)
      if @blue_atlas_monitor && !BlueMapIDRegionalAtlas.live?(@blue_region_view)
        @healspot=nil
        BlueMapIDLocalFly.invalidate if BlueMapIDLocalFly.respond_to?(:invalidate)
        throw(:blue_mapid_atlas_closed,nil)
      end
      super
    end

    def pbEndScene(*args,&block)
      return nil if @blue_atlas_blocked
      super
    ensure
      @blue_region_view=nil
      @blue_atlas_armed=false
    end
  end

  module Dex
    def pbStartScene(*args)
      return super unless BlueMapIDRegionalAtlas.managed?
      @blue_dex_atlas=BlueMapIDRegionalAtlas.build(method(:pbResolveBitmap))
      @blue_dex_managed=true
      @blue_blank_bitmaps=[]
      original=args.dup
      original[2]=@blue_dex_atlas ? @blue_dex_atlas.index : EMPTY_INDEX
      BlueMapIDRegionalAtlas.with_context(self,:dex,@blue_dex_atlas,@blue_blank_bitmaps) {super(*original)}
    end

    def setRegionMapGraphic
      return super unless @blue_dex_managed
      BlueMapIDRegionalAtlas.with_context(self,:dex,@blue_dex_atlas,@blue_blank_bitmaps) {super}
    end

    def refreshAreaVariables
      return super unless @blue_dex_managed
      unless BlueMapIDRegionalAtlas.live?(@blue_dex_atlas)
        @initialLocData=[];@initialEncTypeData={};@locData=[];@encTypeData={}
        @initialSpecies=@species;@filterMenuActive=false;@noArea=true
        @avRegions=[]
        return
      end
      BlueMapIDRegionalAtlas.with_context(self,:metadata,@blue_dex_atlas) {super}
    end

    def getEncounterMapAreas
      return super unless @blue_dex_managed
      return [[],{}] unless BlueMapIDRegionalAtlas.live?(@blue_dex_atlas)
      BlueMapIDRegionalAtlas.with_context(self,:encounters,@blue_dex_atlas) {super}
    end

    def pbGetEncounterPoints
      return super unless @blue_dex_managed
      return [] unless BlueMapIDRegionalAtlas.live?(@blue_dex_atlas)
      if defined?(BluePaldeaPokedexProjection) && BluePaldeaPokedexProjection.active?(@blue_dex_atlas)
        stamp=BluePaldeaPokedexProjection.stamp(self)
        if stamp!=@blue_paldea_dex_stamp
          @initialSpecies=nil  # Invalidate ARM's cached method/map list on same-species form/time changes.
          @blue_paldea_dex_stamp=stamp
        end
      end
      BlueMapIDRegionalAtlas.with_context(self,:encounters,@blue_dex_atlas) {super}
    end

    def pbFindEncounter(types,species)
      if defined?(BluePaldeaPokedexProjection::SelectedMethods) &&
         types.is_a?(BluePaldeaPokedexProjection::SelectedMethods)
        return types.any? { |_,slots| slots.any? { |slot| slot[1]==species } }
      end
      super
    end

    def drawPageArea
      return super unless @blue_dex_managed
      return super if BlueMapIDRegionalAtlas.live?(@blue_dex_atlas)
      @noArea=true
      %w[areamap areahighlight areaoverlay mapArrowUp mapArrowDown mapArrowLeft mapArrowRight].
        each { |key| @sprites[key].visible=false if @sprites[key] }
      @sprites["areahighlight"]&.bitmap&.clear
      @sprites["background"].setBitmap(_INTL("Graphics/UI/Pokedex/bg_area"))
      overlay=(@sprites["areaText"] || @sprites["overlay"]).bitmap
      overlay.clear
      pbDrawTextPositions(overlay,[[
        _INTL("Mapa regional indisponível nesta área."),Graphics.width/2,Graphics.height/2,:center,
        Color.new(255,255,255),Color.new(32,32,32)]])
    end

    def pbUpdate(*args,&block)
      if @blue_dex_managed && @page==2 && !BlueMapIDRegionalAtlas.live?(@blue_dex_atlas)
        %w[areamap areahighlight].each { |key| @sprites[key].visible=false if @sprites && @sprites[key] }
      end
      super
    end

    def switchAreaRegion(*)
      return if @blue_dex_managed
      super
    end
    def pbRegionMapControls(*)
      return if @blue_dex_managed && !BlueMapIDRegionalAtlas.live?(@blue_dex_atlas)
      super
    end
    [:showChoiceFilterMenu,:showLocFilterMenu,:showEncTypeFilterMenu].each do |name|
      define_method(name) do |*args,&block|
        return if @blue_dex_managed && !BlueMapIDRegionalAtlas.live?(@blue_dex_atlas)
        super(*args,&block)
      end
    end
    def pbEndScene(*args,&block)
      super
    ensure
      @blue_blank_bitmaps&.each { |b| b.dispose unless b.disposed? }
      @blue_blank_bitmaps=nil;@blue_dex_managed=false;@blue_dex_atlas=nil;@blue_paldea_dex_stamp=nil
    end
  end

  module HabitatCatalog
    def areas
      all=super
      return all unless BlueMapIDRegionalAtlas.managed?
      active=BlueMapIDRegionalAtlas.current
      all.select { |row| BlueMapIDRegionalAtlas.local?(row[:map],active) }
    end
    def open_area(area,*args)
      if BlueMapIDRegionalAtlas.managed? && !BlueMapIDRegionalAtlas.local?(area[:map],BlueMapIDRegionalAtlas.current)
        return :back
      end
      super
    end
  end

  module HabitatEntry
    def open(mid)
      return super unless BlueMapIDRegionalAtlas.managed?
      s=BlueMapIDRegionalAtlas.build(method(:pbResolveBitmap))
      point=BlueMapIDRegionalAtlas.point_for(s,mid)
      return BlueMapIDRegionalAtlas.notice unless point
      BlueHabitatMap::Scene.new(mid,point,true,s).run
    end
    def current_index(areas,map=$game_map.map_id)
      return super unless BlueMapIDRegionalAtlas.managed?
      active=BlueMapIDRegionalAtlas.current
      return nil unless BlueMapIDRegionalAtlas.local?(map,active)
      point=BlueMapIDRegionalAtlas.position(map,active)
      areas.index do |a|
        BlueMapIDRegionalAtlas.local?(a[:map],active) &&
          (a[:map]==map || (point && point==BlueMapIDRegionalAtlas.position(a[:map],active)))
      end
    end
  end

  def self.install
    GameData::TownMap.singleton_class.prepend(ScopedTownRecord)
    GameData::Encounter.singleton_class.prepend(ScopedEncounters)
    GameData::MapMetadata.singleton_class.prepend(ScopedDexMetadata)
    IconSprite.prepend(ScopedBitmap)
    Game_Map.prepend(ScopedMetadata)
    PokemonRegionMap_Scene.prepend(Town)
    PokemonPokedexInfo_Scene.prepend(Dex)
    BlueHabitat.singleton_class.prepend(HabitatCatalog)
    BlueHabitatMap.singleton_class.prepend(HabitatEntry)
  end
end
