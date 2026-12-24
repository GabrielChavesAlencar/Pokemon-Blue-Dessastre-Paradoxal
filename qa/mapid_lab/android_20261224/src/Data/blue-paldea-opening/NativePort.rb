# Candidate adapter for verified v6; no title, travel, or save writes.
module BluePocoPaldeaNative
  ROOT = "Data/blue-paldea-opening/".freeze
  DONOR = {8000=>28,8001=>32,8002=>33,8003=>36,8012=>31,8013=>37,
           8014=>38,8027=>30,8028=>29,8029=>35,8031=>34,8004=>39,8006=>40,8007=>41,8018=>42,8034=>45,8058=>46}.freeze
  IDS = DONOR.keys.freeze
  FIRST_SLOT = 290
  SLOT = IDS.each_with_index.to_h { |id,i| [id,FIRST_SLOT+i] }.freeze
  SCRIPT_PIN = "7d0984d7b811adbe872ee022bad09c1d37a234077d5cb1388d6807bfd774b511".freeze
  INDEX_PIN = "2a45c6a97fb8fd43e3d94fbfe045ce7c9fcbd30632f96f8892405774c0f788cb".freeze
  TILESET_PIN = "b331d589e6671d8080f2bed75e8fbc56f0a2af8669c7eef58359eac0d4dcc569".freeze
  THREAD_SCOPE = :blue_poco_paldea_native_scope
  INITIAL = [8027,13,13,2].freeze
  ARRIVAL = [8000,33,11,6].freeze
  AGENT = [8000,34,11,4].freeze

  def self.active?(id)
    @ready == true && IDS.include?(id)
  end

  def self.dimensions(id)
    @data.fetch(id)[:dims].dup
  end

  def self.map_name(id)
    @data.fetch(id)[:name]
  end

  # The title may not have game switches, self-switches or a player yet.
  # Verify the signed source geometry without creating stock Game_Events.
  def self.boot_point?(point)
    id,x,y,dir=point
    return false unless active?(id) && [2,4,6,8].include?(dir)
    data=@data.fetch(id)
    raw=load_data(data[:file])
    delta={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.fetch(dir)
    nx,ny=x+delta[0],y+delta[1]
    return false unless x.between?(0,raw.width-1) && y.between?(0,raw.height-1) &&
      nx.between?(0,raw.width-1) && ny.between?(0,raw.height-1) &&
      raw.events.values.none?{|event| event.x==x && event.y==y}
    role=data[:set]
    mask=1 << ((dir/2)-1)
    [2,1,0].each do |z|
      tile=raw.data[x,y,z]
      next if tile==0
      terrain=GameData::TerrainTag.try_get(role.terrain_tags[tile])
      next if terrain&.ignore_passability
      flags=role.passages[tile]
      return false unless flags.is_a?(Integer) && flags&15!=15 && flags&mask==0
      return true if role.priorities[tile]==0
    end
    false
  rescue StandardError
    false
  end

  def self.exact!(file, pin, max_bytes)
    path = file.split("/")
    raise "Paldea path outside resource namespaces" unless %w[Data Graphics].include?(path[0]) &&
      path.all? { |part| !part.empty? && part != "." && part != ".." }
    prefix = ""
    path.each do |p|
      prefix = prefix.empty? ? p : "#{prefix}/#{p}"
      raise "Paldea resource link: #{file}" if File.symlink?(prefix)
    end
    raise "Paldea resource differs: #{file}" unless pin.match?(/\A[0-9a-f]{64}\z/) &&
      File.file?(file) && File.size(file).between?(1,max_bytes) && @crypto.sha256(File.binread(file)) == pin
    true
  end

  def self.read_pins!(pin)
    path = ROOT + "Pins.txt"
    exact!(path,pin,100_000)
    result = {}
    File.binread(path).each_line do |line|
      file,hash = line.chomp.split("=",2)
      raise "Paldea malformed or duplicate pin" unless hash && !result.key?(file) &&
        file.match?(/\A(?:Data\/blue-paldea-opening|Graphics\/(?:Pictures|Tilesets|Trainers|Characters))\/[A-Za-z0-9_ .\/-]+\z/)
      exact!(file,hash,2_000_000)
      result[file] = hash
    end
    raise "Paldea incomplete bundle" unless result.size == 473
    result.freeze
  end

  def self.read_regional_data!(pins)
    owners = ROOT+"DonorMapInfos.rxdata"
    roles = ROOT+"DonorTilesets.rxdata"
    raise "Paldea missing donor pins" unless pins.key?(owners) && pins.key?(roles)
    index = load_data(owners)
    all_roles = load_data(roles)
    base_index = load_data("Data/MapInfos.rxdata")
    raise "Paldea base index differs" unless base_index.is_a?(Hash) &&
      IDS.none?{|id| base_index.key?(id) || File.exist?(format("Data/Map%03d.rxdata",id))}
    raise "Paldea donor roles differ" unless all_roles.is_a?(Array) && all_roles.length == 46
    segin_role = ROOT+"SeginRole46.rxdata"
    segin_info = ROOT+"SeginMapInfo.rxdata"
    raise "Missing seals for Segin map and role" unless pins.key?(segin_role) && pins.key?(segin_info)
    # These singletons are data owned by map 8058; never replace the Android
    # or virtual global tileset arrays to add one Star base.
    isolated_role = load_data(segin_role)
    isolated_info = load_data(segin_info)
    @data = IDS.to_h do |id|
      file = ROOT+"Map#{id}.rxdata"
      raise "Paldea map pin missing" unless pins.key?(file)
      raw = load_data(file)
      slot = DONOR.fetch(id)
      set = id == 8058 ? isolated_role : all_roles[slot]
      info = id == 8058 ? isolated_info : index[id]
      raise "Paldea wrong donor #{id}" unless raw.is_a?(RPG::Map) && raw.tileset_id == slot &&
        raw.respond_to?(:tileset_id=) && info.is_a?(RPG::MapInfo) && info.parent_id == 0 &&
        set.is_a?(RPG::Tileset) && set.id == slot && set.tileset_name == "PaldeaApprovedGeometry#{id}" &&
        set.autotile_names.all?{|v| v.nil? || v.empty?} && raw.width > 0 && raw.height > 0
      virtual_set = set.dup
      virtual_set.id = SLOT.fetch(id)
      [id,{file:file.freeze,dims:[raw.width,raw.height].freeze,name:info.name.sub(/ \[QA\]\z/,"").freeze,
           set:virtual_set}.freeze]
    end.freeze
    true
  end

  def self.role_prefix?(rows)
    return false unless rows.is_a?(Array) && rows[213]&.tileset_name == "BlueLab_UnovaOpening"
    case rows.length
    when 261
      true
    when 268
      rows[261,7].map(&:id) == (261...268).to_a &&
        rows[261,7].all? { |value| value.tileset_name.start_with?("Unova") }
    when 280
      defined?(BluePocoDecadesGraphics) && BluePocoDecadesGraphics.suffix_owned?(rows) &&
        rows[261,7].map(&:id) == (261...268).to_a &&
        rows[261,7].all? { |value| value.tileset_name.start_with?("Unova") }
    else
      false
    end
  end

  def self.virtual_role(rows,args)
    scope=Thread.current[THREAD_SCOPE]
    return nil unless scope && scope[0].equal?(rows) && args.length == 1 &&
      args[0].is_a?(Integer) && args[0] == SLOT.fetch(scope[1])
    @data.fetch(scope[1])[:set]
  end

  module VirtualRoleLookup
    def [](*args)
      BluePocoPaldeaNative.virtual_role(self,args) || super
    end
  end

  def self.with_scope(id)
    rows = $data_tilesets
    raise "Paldea incompatible native tileset registry" unless active?(id) && role_prefix?(rows) &&
      rows.length < FIRST_SLOT
    unless rows.singleton_class.ancestors.include?(VirtualRoleLookup)
      rows.singleton_class.prepend(VirtualRoleLookup)
    end
    previous = Thread.current[THREAD_SCOPE]
    Thread.current[THREAD_SCOPE] = [rows,id].freeze
    begin
      yield
    ensure
      Thread.current[THREAD_SCOPE] = previous
    end
  end

  def self.read_owned_map(id)
    raw = yield(@data.fetch(id)[:file])
    raise "Paldea map construction changed" unless raw.is_a?(RPG::Map) && raw.tileset_id == DONOR.fetch(id) &&
      [raw.width,raw.height] == @data.fetch(id)[:dims]
    raw.tileset_id = SLOT.fetch(id)
    raw
  end

  module Engine
    def setup(id,*args,&block)
      return super unless BluePocoPaldeaNative.active?(id)
      BluePocoPaldeaNative.with_scope(id) { super(id,*args,&block) }
    end
    def updateTileset(*args,&block)
      return super unless BluePocoPaldeaNative.active?(@map_id)
      BluePocoPaldeaNative.with_scope(@map_id) { super(*args,&block) }
    end
    def name(*args)
      return super unless BluePocoPaldeaNative.active?(@map_id)
      BluePocoPaldeaNative.map_name(@map_id)
    end
    private
    def load_data(path,*args)
      if BluePocoPaldeaNative.active?(@map_id) && path == format("Data/Map%03d.rxdata",@map_id)
        return BluePocoPaldeaNative.read_owned_map(@map_id) { |resource| super(resource,*args) }
      end
      super
    end
  end


  # DexNav reads the destination map from Scene_Map during its audio fade.
  # Resolve only the exact virtual map for that call, not other load_data uses.
  module SceneAudioMap
    def autofade(id)
      return super unless BluePocoPaldeaNative.active?(id)
      previous = @blue_paldea_fade_map
      @blue_paldea_fade_map = id
      begin
        super
      ensure
        @blue_paldea_fade_map = previous
      end
    end

    private

    def load_data(path, *args)
      id = @blue_paldea_fade_map
      if id && BluePocoPaldeaNative.active?(id) && path == format("Data/Map%03d.rxdata", id)
        return BluePocoPaldeaNative.read_owned_map(id) { |file| super(file, *args) }
      end
      super
    end
  end

  module FactoryGeometry
    def getMapDims(id,*args)
      return super unless BluePocoPaldeaNative.active?(id) && args.empty?
      BluePocoPaldeaNative.dimensions(id)
    end
  end

  # Validate all guards before activating dimensions or map routing. Intentionally
  # does not register personal save callbacks or expose player-facing entry.
  # Native bootstrap caller must put this after all existing plugin aliases.
  def self.bind!(crypto,manifest_pin)
    return true if @ready
    raise "Paldea wrong install" unless defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned?
    raise "Paldea native seams missing" unless defined?(Game_Map) && defined?(MapFactoryHelper) && defined?(Spriteset_Map) &&
      Game_Map.method_defined?(:updateTileset) && MapFactoryHelper.respond_to?(:getMapDims) && role_prefix?($data_tilesets) &&
      defined?(BluePocoUnovaOpening) && BluePocoUnovaOpening.ready? && defined?(BluePocoDecadesGraphics)
    @crypto=crypto
    exact!("Data/Scripts.rxdata",SCRIPT_PIN,2_000_000)
    exact!("Data/MapInfos.rxdata",INDEX_PIN,2_000_000)
    exact!("Data/Tilesets.rxdata",TILESET_PIN,3_000_000)
    pins=read_pins!(manifest_pin)
    read_regional_data!(pins)
    %w[Story.rb Raster.rb].each do |name|
      file=ROOT+name
      raise "Paldea missing story/render seal" unless pins.key?(file)
      load file
    end
    art = ROOT+"ArtazonPort.rb"
    raise "Artazon script is not sealed" unless pins.key?(art)
    load art
    raise "Artazon event owners not found" unless defined?(PaldeaArtazonRoad) && defined?(PaldeaArtazonSunflora) && defined?(PaldeaArtazonBrassius)
    raise "Paldea story/render symbols missing" unless defined?(PaldeaOpeningStarter) && defined?(PaldeaApprovedRasterQA) &&
      defined?(PaldeaCortondoTrial::Raster) && !Spriteset_Map.ancestors.include?(PaldeaCortondoTrial::Raster)
    Scene_Map.prepend(SceneAudioMap) if Scene_Map.method_defined?(:autofade)
    Game_Map.prepend(Engine)
    MapFactoryHelper.singleton_class.prepend(FactoryGeometry)
    Spriteset_Map.prepend(PaldeaApprovedRasterQA)
    Spriteset_Map.prepend(PaldeaCortondoTrial::Raster)
    @ready = true
  end
end
