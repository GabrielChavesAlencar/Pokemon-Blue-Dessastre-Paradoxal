# Read-only asset proof for the isolated Windows opening candidate.
# No game startup, event registration, save reads or disk writes.
require "digest"
module BlueGalarOpeningAssetWitness
  MAP_PATH= /\AData\/Map([0-9]{4})\.rxdata\z/
  WEDGEHURST={center:7098,lab:7024,magnolia:7025,r01:7011,r02:7012,town:7001}.freeze
  DATA=%w[Data/Tilesets.rxdata Data/regional_dexes.dat].map(&:freeze).freeze

  # The opening lifecycle verifies the canonical manifest before using this
  # witness. decode is the candidate's stock data decoder, never a save loader.
  def self.prepare(root:,files:,events:,decode:)
    return nil unless files.is_a?(Hash)&&events.is_a?(Hash)&&events.size==9&&decode.is_a?(Proc)&&
      events.keys.all?{|id|id.is_a?(Integer)&&id.between?(7000,7999)}
    assets=(DATA+events.keys.map{|id|"Data/Map#{id}.rxdata"}).to_h do |name|
      pin=files[name]
      return nil unless sha?(pin)
      [name,pin.dup.freeze]
    end
    return nil if !root.is_a?(String)||File.symlink?(root)
    base=File.realpath(root)
    return nil unless File.directory?(base)
    Witness.new(base,files,assets,events,decode).prepare
  rescue StandardError
    nil
  end

  def self.sha?(s);s.is_a?(String)&&s.match?(/\A[a-f0-9]{64}\z/);end

  class Witness
    def initialize(base,files,assets,events,decode)
      @base,@files,@assets,@events,@decode=base,files,assets,events,decode
      @proof={}
    end

    def prepare
      return nil unless defined?(RPG::Map)
      roles=verified_load("Data/Tilesets.rxdata",@assets.fetch("Data/Tilesets.rxdata"))
      return nil unless roles.is_a?(Array)
      @events.each do |id,witnessed|
        path="Data/Map#{id}.rxdata"
        map=verified_load(path,@assets.fetch(path))
        return nil unless map.is_a?(RPG::Map)&&map.tileset_id.is_a?(Integer)&&map.tileset_id.positive?&&
          map.events.is_a?(Hash)&&map.events.keys.sort==witnessed&&map.encounter_list.empty?
        role=roles[map.tileset_id]
        return nil unless role&&role.id==map.tileset_id&&role.tileset_name.is_a?(String)&&
          role.tileset_name.match?(/\AQA_Galar[A-Za-z0-9_]+\z/)
        atlas="Graphics/Tilesets/#{role.tileset_name}.png"
        art_pin=@files[atlas]
        return nil unless BlueGalarOpeningAssetWitness.sha?(art_pin)&&read_pinned(atlas,art_pin)
        return nil if @proof.values.any?{|old|old[:slot]==map.tileset_id || old[:atlas]==atlas}
        @proof[id]={path:path.freeze,slot:map.tileset_id,atlas:atlas.freeze,
          shape:[map.width,map.height].freeze,plane:pack(map.data),events:map.events.transform_values{|e|pack(e)}.freeze,
          collision:[role.passages,role.priorities,role.terrain_tags].map{|t|pack(t)}.freeze}.freeze
      end
      @roles=roles
      dex=verified_load("Data/regional_dexes.dat",@assets.fetch("Data/regional_dexes.dat"))
      return nil unless dex.is_a?(Array)&&dex.size==36&&dex.all?{|row|row.is_a?(Array)&&row.all?{|id|id.is_a?(Symbol)}}
      @dex=pack(dex)
      @proof.freeze
      self
    end

    def verified_load(path,pin)
      return nil unless @assets[path]&&@assets[path]==pin
      raw=read_pinned(path,pin)
      @decode.call(raw) if raw
    rescue StandardError
      nil
    end

    def resolve_route_role(body,pin)
      row=@proof[7011]
      return nil unless row&&body.is_a?(String)&&body.bytesize.between?(1,16*1024*1024)&&
        @assets[row[:path]]==pin&&Digest::SHA256.hexdigest(body)==pin
      map=@decode.call(body)
      return nil unless map.is_a?(RPG::Map)&&map.tileset_id==row[:slot]&&pack(map.data)==row[:plane]
      [map,@roles[row[:slot]]].freeze
    rescue StandardError
      nil
    end

    def verify_live(map,pin)
      return false unless defined?(Game_Map)&&map.is_a?(Game_Map)
      row=@proof[map.map_id]
      return false unless row&&pin==@assets[row[:path]]&&[map.width,map.height]==row[:shape]&&
        map.tileset_id==row[:slot]&&map.encounter_list.empty?&&pack(map.data)==row[:plane]&&
        [map.passages,map.priorities,map.terrain_tags].map{|t|pack(t)}==row[:collision]&&
        map.events.keys.sort==row[:events].keys.sort
      map.events.all?{|id,event|pack(event.instance_variable_get(:@event))==row[:events][id]}
    rescue StandardError
      false
    end

    def verify_role(source,role,id,pin)
      row=@proof[id]
      return false unless row&&WEDGEHURST[role]==id&&pin==@assets[row[:path]]
      source==:disk ? true : source.map_id==id&&verify_live(source,pin)
    rescue StandardError
      false
    end

    def verify_dex(region,index,pin,rows)
      return false unless region==:galar&&index==35&&BlueGalarOpeningAssetWitness.sha?(pin)
      # Compare the same ordered regional species list as the compiler, not
      # the player's Pokédex flags. The native catalog must expose this reader.
      return false unless rows.is_a?(Array)&&rows.size==36&&pack(rows)==@dex
      list=rows[index]
      list.is_a?(Array)&&list.size==400&&list.uniq.size==400&&list.all?{|id|id.is_a?(Symbol)}&&
        Digest::SHA256.hexdigest(list.join("\n")+"\n")==pin
    rescue StandardError
      false
    end

    private
    def pack(value);Marshal.dump(value).freeze;end

    def read_pinned(relative,pin)
      return nil unless DATA.include?(relative)||MAP_PATH.match?(relative)||relative.match?(/\AGraphics\/Tilesets\/QA_Galar[A-Za-z0-9_]+\.png\z/)
      p=@base
      return nil unless relative.split("/").all?{|name|p=File.join(p,name);!File.symlink?(p)}
      return nil unless File.file?(p)&&File.realpath(p).start_with?(@base+File::SEPARATOR)
      size=File.size(p)
      return nil unless size.between?(1,16*1024*1024)
      bytes=File.binread(p,size+1)
      bytes.freeze if bytes.bytesize==size&&Digest::SHA256.hexdigest(bytes)==pin
    end
  end
  private_constant :Witness,:DATA,:MAP_PATH,:WEDGEHURST
end
