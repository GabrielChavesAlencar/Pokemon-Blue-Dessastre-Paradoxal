# Offline assembly candidate. Requires independent SHA pins, an isolated
# profile, and a dedicated asset directory. Nothing executes on file load.
module BlueKantoRocketMount
  ROOT = "/storage/emulated/0/Download/BlueMapID-Android-Kalos-QA-20261213-1530"
  MAPS = [372,658,659,660,661,662,663].freeze
  TITLES = ["Game Corner","Esconderijo Rocket B1","Esconderijo Rocket B2","Esconderijo Rocket B3","Esconderijo Rocket B4","Elevador Rocket"].freeze
  ALIAS_ROOT = "Data/blue-kanto-rocket-qa"
  LOADER_KEYS = (MAPS.map{|i|sprintf("Data/Map%03d.rxdata",i)}+["Data/MapInfos.rxdata"]).freeze
  @ready=false
  SHARED_SLOT = 320
  ROCKET_FLOORS = [659,660,661,662].freeze
  THREAD_ROLE = :blue_kanto_rocket_private_bank
  ROLE_COUNTS = [261,268,280].freeze

  def self.compatible_rows?(rows)
    rows.is_a?(Array) && ROLE_COUNTS.include?(rows.length) &&
      rows[213]&.tileset_name == "BlueLab_UnovaOpening" &&
      (rows.length == 261 || rows[261,7].map(&:id) == (261...268).to_a) &&
      (rows.length != 280 ||
        (defined?(BluePocoDecadesGraphics) && BluePocoDecadesGraphics.suffix_owned?(rows)))
  end

  def self.virtual_role(rows,args)
    state = Thread.current[THREAD_ROLE]
    return nil unless state && rows.equal?(state[0]) && args.length==1 && args[0]==SHARED_SLOT
    @tile_view
  end

  module PrivateBank
    def [](*args)
      BlueKantoRocketMount.virtual_role(self,args) || super
    end
  end

  def self.borrow_bank(map_id)
    return yield unless ready? && ROCKET_FLOORS.include?(map_id)
    rows = $data_tilesets
    raise "Rocket cannot resolve verified tileset prefix" unless compatible_rows?(rows) && @tile_view
    rows.singleton_class.prepend(PrivateBank) unless rows.singleton_class.ancestors.include?(PrivateBank)
    before = Thread.current[THREAD_ROLE]
    Thread.current[THREAD_ROLE] = [rows,map_id].freeze
    begin
      yield
    ensure
      Thread.current[THREAD_ROLE] = before
    end
  end

  module PrivateBankEngine
    def setup(map_id,*args,&block)
      BlueKantoRocketMount.borrow_bank(map_id) { super(map_id,*args,&block) }
    end
    def updateTileset(*args,&block)
      BlueKantoRocketMount.borrow_bank(@map_id) { super(*args,&block) }
    end
  end

  def self.ready?
    @ready==true && defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      BlueKalosAndroidBoot::ROOT==ROOT
  end

  def self.map_bytes(path)
    ready? && @bodies && @bodies[path]
  end

  module LocalRoomLoad
    def load_data(path)
      key=path.is_a?(String) ? path.tr("\\","/").sub(%r{\A\./},"") : nil
      bytes=BlueKantoRocketMount.map_bytes(key)
      if bytes
        data = Marshal.load(bytes)
        if data.is_a?(RPG::Map) && data.tileset_id == 261 &&
          %w[Data/Map659.rxdata Data/Map660.rxdata Data/Map661.rxdata Data/Map662.rxdata].include?(key)
          data.tileset_id = SHARED_SLOT
        end
        return data
      end
      super
    end
    private :load_data
  end

  def self.safe_file(path,max)
    !File.symlink?(path) && File.file?(path) && File.size(path).between?(1,max)
  end

  def self.bind!(crypto, pins)
    return true if ready?
    return false unless defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      BlueKalosAndroidBoot::ROOT==ROOT && compatible_rows?($data_tilesets) && defined?(Game_Map) &&
      defined?(BlueKantoRocketCatalog) && defined?(BlueKantoRocketHideout)
    return false unless pins.is_a?(Hash) && crypto.respond_to?(:sha256)
    mine=LOADER_KEYS.map{|f| "#{ALIAS_ROOT}/#{File.basename(f)}"}+[ALIAS_ROOT+"/tileset261.rxdata"]
    return false unless mine.all?{|k| pins.key?(k)}
    bodies={}
    rollback=[]
    pins.each do |f,d|
      raise "bad Rocket path" unless f.is_a?(String) && f.match?(%r{\A(?:Data/blue-kanto-rocket-qa/[a-zA-Z0-9_.-]+|Graphics/(?:Characters|Tilesets|Autotiles)/BlueKantoRocket[A-Za-z0-9_.-]+[.]png|Audio/BGM/Blue_Kanto_FRLG_(?:41|45)[.]ogg)\z})
      raise "bad Rocket digest" unless d.is_a?(String) && d.match?(/\A[a-f0-9]{64}\z/) && safe_file(f,8_000_000)
      b=File.binread(f)
      raise "changed Rocket asset" unless crypto.sha256(b)==d
      bodies[f]=b.freeze if mine.include?(f)
    end
    compiled=LOADER_KEYS.to_h{|k|[k,bodies.fetch("#{ALIAS_ROOT}/#{File.basename(k)}")]}
    index=Marshal.load(compiled.fetch("Data/MapInfos.rxdata"))
    raise "missing Rocket MapInfo" unless MAPS.all?{|id|index[id]}
    raise "native ranges already occupied" if MAPS.drop(1).any?{|id|File.exist?(sprintf("Data/Map%03d.rxdata",id)) || GameData::MapMetadata.exists?(id)}
    MAPS.each do |id|
      m=Marshal.load(compiled.fetch(sprintf("Data/Map%03d.rxdata",id)))
      expected=case id;when 372; 28;when 658;12;when 663;10;else 261;end
      raise "unverified Rocket floor" unless m.is_a?(RPG::Map) && m.tileset_id==expected
    end
    tile=Marshal.load(bodies.fetch(ALIAS_ROOT+"/tileset261.rxdata"))
    raise "unverified Rocket tile bank" unless tile.is_a?(RPG::Tileset) && tile.id==261 && tile.tileset_name=="BlueKantoRocketInteriorQA"
    trainers,item=BlueKantoRocketCatalog.build
    raise "native Rocket parties incomplete" unless trainers.is_a?(Array) && trainers.size==13 && item.is_a?(Hash)
    metadata=TITLES.each_with_index.map{|name,i|{id:658+i,real_name:name,outdoor_map:false}}
    [[GameData::Trainer,trainers],[GameData::Item,[item]],[GameData::MapMetadata,metadata]].each do |klass,rows|
      rows.each do |row|
        id=row.fetch(:id)
        dict=klass.const_get(:DATA)
        raise "Rocket registry collision" if dict.key?(id)
        rollback << [dict,id]
        klass.register(row)
        raise "Rocket registration missing" unless dict.key?(id)
      end
    end
    tile.id=SHARED_SLOT
    @tile_view=tile
    @bodies=compiled.freeze
    Object.prepend(LocalRoomLoad) unless Object.ancestors.include?(LocalRoomLoad)
    Game_Map.prepend(PrivateBankEngine) unless Game_Map.ancestors.include?(PrivateBankEngine)
    @ready=true
  rescue StandardError,ScriptError
    @ready=false
    @bodies=nil
    rollback&.reverse_each{|dict,id|dict.delete(id)}
    @tile_view=nil
    false
  end
end

# frozen_string_literal: true
module BlueKantoRocketMount
  CONTINUE_DOORS_17 = {12 => [34,26,9,13],13 => [39,25,30,8]}.freeze
  def self.restore_saved_celadon_doors_17(map)
    return 0 unless ready? && map.is_a?(Game_Map) && map.map_id == 372
    current = map.events
    raw = map.instance_variable_get(:@map)
    return 0 unless current.is_a?(Hash) && raw.is_a?(RPG::Map) &&
      raw.width == 60 && raw.height == 49 && raw.tileset_id == 28 &&
      raw.events.is_a?(Hash)
    missing = CONTINUE_DOORS_17.keys.reject { |id| current.key?(id) || raw.events.key?(id) }
    return 0 if missing.empty?
    bytes = map_bytes("Data/Map372.rxdata")
    return 0 unless bytes
    authored = Marshal.load(bytes)
    return 0 unless authored.is_a?(RPG::Map)
    additions = missing.map do |id|
      x,y,dx,dy = CONTINUE_DOORS_17.fetch(id)
      ev = authored.events[id]
      return 0 unless ev.is_a?(RPG::Event) && ev.id == id && [ev.x,ev.y] == [x,y]
      return 0 unless ev.pages.any? { |p| p.trigger == 1 && p.list.any? { |c|
        c.code == 201 && c.parameters[0,4] == [0,658,dx,dy]
      } }
      [id,ev,Game_Event.new(372,ev,map)]
    end
    additions.each { |id,entry,actor| raw.events[id]=entry; current[id]=actor }
    additions.length
  end
  module ContinueDoors17
    def setMapChanged(*args,&block)
      BlueKantoRocketMount.restore_saved_celadon_doors_17($game_map)
      super(*args,&block)
    end
  end
  def self.install_continue_doors_17
    return false unless ready? && defined?(PokemonMapFactory)
    PokemonMapFactory.prepend(ContinueDoors17) unless PokemonMapFactory.ancestors.include?(ContinueDoors17)
    true
  end
end
