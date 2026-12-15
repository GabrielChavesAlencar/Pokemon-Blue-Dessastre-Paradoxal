# Decades POCO graphical compatibility. Physical map files never change.
module BluePocoDecadesGraphics
  ROOT="Data/blue-decades-poco/"
  FIRST=268
  def self.suffix_owned?(roles)
    @roles && roles.length==FIRST+@roles.length &&
      roles[FIRST,@roles.length].map(&:tileset_name)==@roles.map(&:tileset_name)
  end
  def self.mount!
    BluePocoUnovaOpening.mount_roles!
    return if suffix_owned?($data_tilesets)
    raise "Decades: unexpected tileset count" unless $data_tilesets.length==FIRST
    $data_tilesets=$data_tilesets+@roles
  end
  def self.uri(id)
    entry=@maps[id]
    return nil unless entry
    bank,original_pin,compact_pin=entry
    name=format("Map%04d.rxdata",id)
    old="Data/"+name
    candidate=ROOT+name
    return nil unless exact?(old,original_pin,1_000_000) && exact?(candidate,compact_pin,1_000_000)
    if !@verified[bank]
      sheet="Graphics/Tilesets/Blue_Decades_Poco_#{bank}.png"
      return nil unless exact?(sheet,@banks[bank],2_000_000)
      @verified[bank]=true
    end
    candidate
  rescue SystemCallError, IOError
    nil
  end
  def self.exact?(path,digest,limit)
    File.file?(path) && !File.symlink?(path) && File.size(path)<=limit &&
      @crypto.sha256(File.binread(path))==digest
  end
  module Engine
    def setup(map_id,*args)
      BluePocoDecadesGraphics.mount! if BluePocoDecadesGraphics.active?(map_id)
      super
    end
    def updateTileset(*args)
      BluePocoDecadesGraphics.mount! if BluePocoDecadesGraphics.active?(@map_id)
      super
    end
    private
    def load_data(path,*args)
      if path.is_a?(String) && (m=/\AData\/Map(9[0-9]{3})\.rxdata\z/.match(path))
        substitute=BluePocoDecadesGraphics.uri(m[1].to_i)
        return super(substitute,*args) if substitute
      end
      super
    end
  end
  def self.active?(id); @maps.key?(id); end
  def self.bind!(crypto, pin)
    @crypto=crypto
    raise "Decades index mismatch" unless exact?(ROOT+"Index.rxdata",pin,150_000)
    @maps,@banks,role_pin=load_data(ROOT+"Index.rxdata")
    raise "Decades roles mismatch" unless exact?(ROOT+"Roles.rxdata",role_pin,300_000)
    @roles=load_data(ROOT+"Roles.rxdata")
    raise "Decades invalid registry" unless @maps.size==206 && @maps.key?(9077) &&
       @roles.map(&:id)==(FIRST...FIRST+@roles.size).to_a &&
       @banks.keys.sort==@roles.map(&:id) &&
       @maps.all?{|k,e| k.between?(9000,9999) && @banks.key?(e[0])}
    @verified={}
    Game_Map.prepend(Engine)
    true
  end
end

