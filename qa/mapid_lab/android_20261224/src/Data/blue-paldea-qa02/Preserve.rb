module BluePaldeaMomSpriteV2
  NAME="BluePaldeaAuthor_MomPaldea".freeze
  EVENT="Paldea: Mom at home [QA]".freeze
  def self.owner?(ev)
    return false unless ev.is_a?(Game_Event) && ev.map_id==8027 && ev.id==4 &&
      ev.character_name=="" && ev.trigger==1 && ev.through &&
      !ev.instance_variable_get(:@erased) && BluePocoPaldeaNative.active?(8027)
    owned=ev.instance_variable_get(:@event)
    owned.is_a?(RPG::Event) && owned.id==4 && owned.name==EVENT &&
      [owned.x,owned.y]==[51,15]
  end
  class RenderOnly
    def initialize(original)
      @original=original
    end
    def character_name; NAME; end
    %i[tile_id character_hue bush_depth width height map].each do |getter|
      define_method(getter){ @original.public_send(getter) }
    end
    def sprite_size=(value)
      @original.sprite_size=value
    end
  end
  module ScopedRefresh
    def refresh_graphic(*args,**kwargs,&block)
      raw=@character
      return super unless BluePaldeaMomSpriteV2.owner?(raw)
      begin
        @character=BluePaldeaMomSpriteV2::RenderOnly.new(raw)
        super
      ensure
        @character=raw
      end
    end
  end
  def self.install!(crypto)
    return false unless defined?(BluePocoPaldeaNative) && BluePocoPaldeaNative.active?(8027) &&
      Sprite_Character.method_defined?(:refresh_graphic)
    files={
      "Data/blue-paldea-opening/Map8027.rxdata"=>"40773556540642605730e396b71a3ad5584282efd447d4b703382706a7359af2",
      "Graphics/Characters/#{NAME}.png"=>"32d7f54633ba92818a72cb152321c0c2ec9ec05de91897b050217275c9a86f98"
    }
    valid=files.all? do |f,pin|
      File.file?(f) && !File.symlink?(f) && crypto.sha256(File.binread(f))==pin
    end
    return false unless valid
    Sprite_Character.prepend(ScopedRefresh) unless Sprite_Character.ancestors.include?(ScopedRefresh)
    true
  end
end

module BluePocoPaldeaMedaliField
  WEST=["Blue_Paldea_West_Walking.ogg","d245b623fc406baf094bc4da468decd26a0607224facba9ec5fbc7d8902235a1"].freeze
  CITY=["Blue_Paldea_Medali_Porto.ogg","011e334b2bde7ff39c78a3aa26cae33508a2f43de94bd9bf25699fc4f8e2760a"].freeze
  GYM=["Blue_Paldea_Gym_Lobby.ogg","286cb0cbf599b10278d6ec42c4051e6b2a9f056162c21159cd2c0db2b13ee3b1"].freeze
  ART=["Blue_Paldea_Artazon.ogg","940d0d5ab645d198e2abbc45ead46e1749c622064ce17a839851cfce8d680c0b"].freeze
  CAS=["Blue_Paldea_Cascarrafa.ogg","214d284b62d617e164f486ec0e9eec04be090047474af36c2d59c5e9ad5d1ec7"].freeze
  DES=["Blue_Paldea_Asado_Walking.ogg","ba143a58b54195db0d7229fea203df2dd135117ba3781b74f87068113d0e30fe"].freeze
  TRACK={8007=>CITY,8009=>CITY,8018=>WEST,8019=>WEST,8020=>WEST,8004=>ART,8006=>CAS,8034=>DES}.freeze
  def self.owned?(id)
    if [8004,8006,8007,8018,8034].include?(id)
      return !!(defined?(BluePocoPaldeaNative) && BluePocoPaldeaNative.active?(id))
    end
    !!(defined?(PaldeaWestRoadDraftProfile) && PaldeaWestRoadDraftProfile.active? && PaldeaWestRoadDraftProfile.row(id))
  end
  def self.bound_name(world, data, explicit)
    id=world && world.map_id
    return nil unless TRACK.key?(id) && owned?(id) && !explicit && data && data.bgm
    name=data.bgm.name.to_s
    unsigned_empty=!data.autoplay_bgm && name.empty?
    prior_provisional=(id==8018 || id==8019) && data.autoplay_bgm && name=="Blue_Paldea_SV_027.ogg"
    original=world.instance_variable_get(:@blue_music_original)
    opening_unset=id==8004 && name.empty? && data.autoplay_bgm &&
      original.is_a?(Array) && original[0].equal?(false) && original[1] && original[1].name.to_s.empty?
    return nil unless unsigned_empty || prior_provisional || opening_unset
    @verified && @verified[TRACK[id]]
  end
  module Override
    def apply_map(world)
      before=super
      if world && BluePocoPaldeaMedaliField::TRACK.key?(world.map_id)
        data=world.instance_variable_get(:@map)
        key=BluePocoPaldeaMedaliField.bound_name(world,data,entry("map",world.map_id))
        if key
          data.bgm=RPG::AudioFile.new(key,80,100)
          data.autoplay_bgm=true
        end
      end
      before
    end
  end
  def self.install!(crypto)
    return false unless defined?(BlueMusic) && BlueMusic.respond_to?(:apply_map) &&
      BlueMusic.respond_to?(:entry) && BlueMusic.respond_to?(:valid_track?)
    names={}
    [WEST,CITY,GYM,ART,CAS,DES].each do |pair|
      key,pin=pair
      path="Audio/BGM/"+key
      return false unless File.file?(path) && !File.symlink?(path) && (5..32_000_000).cover?(File.size(path))
      return false unless File.open(path,"rb"){|f| f.read(4)}=="OggS" && BlueMusic.valid_track?(key)
      line=IO.popen(["/system/bin/toybox","sha256sum",path],"rb"){|pipe|pipe.read(256)}
      return false unless $? && $?.success? && line && line.split(" ",2)[0]==pin
      names[pair]=key
    end
    @verified=names.freeze
    node=BlueMusic.singleton_class
    node.prepend(Override) unless node.ancestors.include?(Override)
    true
  rescue SystemCallError
    false
  end
end

