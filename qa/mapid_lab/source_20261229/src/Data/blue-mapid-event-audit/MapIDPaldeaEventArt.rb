# encoding: UTF-8
# Visual-only Paldea atlas corrections. No raw event, trigger, collision, condition or save writes.
module MapIDPaldeaEventArt
  ROWS={
    [8009,12]=>[42,35,"Paldea: Ice cream stand clue [QA]","PaldeaMedali.act(@event_id,get_character(0),:stand,42,34) if defined?(PaldeaMedali)","BluePaldeaMedaliIceCreamStand"].freeze,
    [8027,5]=>[19,12,"Paldea: bag and hat by the bed [QA]","PaldeaOpeningIntroCue.run(@event_id, get_character(0), :gear)","BluePaldeaOpeningBagHat"].freeze,
    [8058,2]=>[6,4,"Paldea: Starfall segin bell [QA]","PaldeaStarfall.on_event(@event_id,get_character(0),:bell,:segin)","BluePaldeaStarfallBell"].freeze,
    [8059,2]=>[16,11,"Paldea: Starfall schedar bell [QA]","PaldeaStarfall.on_event(@event_id,get_character(0),:bell,:schedar)","BluePaldeaStarfallBell"].freeze,
    [8060,2]=>[12,9,"Paldea: Starfall navi bell [QA]","PaldeaStarfall.on_event(@event_id,get_character(0),:bell,:navi)","BluePaldeaStarfallBell"].freeze,
    [8061,2]=>[10,9,"Paldea: Starfall ruchbah bell [QA]","PaldeaStarfall.on_event(@event_id,get_character(0),:bell,:ruchbah)","BluePaldeaStarfallBell"].freeze,
    [8062,2]=>[14,11,"Paldea: Starfall caph bell [QA]","PaldeaStarfall.on_event(@event_id,get_character(0),:bell,:caph)","BluePaldeaStarfallBell"].freeze
  }.freeze
  BELL_CREWS={8058=>:segin,8059=>:schedar,8060=>:navi,8061=>:ruchbah,8062=>:caph}.freeze
  # Retain the original Starfall visibility lease: no bell before the guard,
  # nor after its barrage. A missing predicate/binding is fail-closed.
  def self.render_row(ev)
    row=art_row(ev)
    return nil unless row
    return row unless row[4]=="BluePaldeaStarfallBell"
    crew=BELL_CREWS[ev.map_id]
    return nil unless crew && defined?(PaldeaStarfall) && $PokemonGlobal &&
      PaldeaStarfall.bound_role(ev.map_id,ev.id,ev)==[:bell,crew] &&
      PaldeaStarfall.visible?(:bell,crew,$PokemonGlobal)
    row
  rescue StandardError,ScriptError
    nil
  end
  # The bird already has its exact native filename in raw event 8009/E10.
  # Supplying this asset restores the original native behavior without a rendering override.
  BIRD=[8009,10,37,30,"PaldeaQAMedaliBird"].freeze
  DIMENSIONS={
    "PaldeaQAMedaliBird"=>[128,128].freeze,
    "BluePaldeaMedaliIceCreamStand"=>[160,192].freeze,
    "BluePaldeaOpeningBagHat"=>[96,96].freeze,
    "BluePaldeaStarfallBell"=>[128,128].freeze
  }.freeze
  # Fail closed until all four exact user-supplied sheets have been generated
  # from the transparent authorized inputs and validated.
  ASSET_PINS={
    "PaldeaQAMedaliBird"=>"39c419d7f4644df1be4fa1db5e507293ff51423d5de98db4ff28547964159603",
    "BluePaldeaMedaliIceCreamStand"=>"1e3617c46f63855e7d6051f72237611ca9c8a0398c9a238aa9676aaf80a4d31f",
    "BluePaldeaOpeningBagHat"=>"18a8da2ed39fc8c99d27b20e5899013bbdeae97a5d1973c6503deedd3d0921c9",
    "BluePaldeaStarfallBell"=>"290bd37cb3176232d138ce4d8e3dbd2e0c7b50f39db7c2bcc8ce8f40772eeab9"
  }.freeze
  RAW_PINS={
    "Data/blue-paldea-campaign-android/Map8009.rxdata"=>"bd847a29f8c1b398d4b6b5ca1caa0778ca464e92ffd5d0f43962301203ecb521",
    "Data/blue-paldea-opening/Map8027.rxdata"=>"40773556540642605730e396b71a3ad5584282efd447d4b703382706a7359af2",
    "Data/blue-paldea-opening/Map8058.rxdata"=>"a2305c1a97cc761c54756f79292a52e2ccbad967a885c63645617a16265d6e89",
    "Data/blue-paldea-campaign-android/Map8059.rxdata"=>"8cd5b87afde3e1aad2b96c3dac577b704d558f832933374579a7ed7dddd71f99",
    "Data/blue-paldea-campaign-android/Map8060.rxdata"=>"582f559a1c4c0b0ebc6343b316828553b14d2d8883b94a4e45b68b29cd4ca01a",
    "Data/blue-paldea-campaign-android/Map8061.rxdata"=>"5ba2e8ba405eb3370137125a2f462eb84d2b1de20df076d328ac766df6988dd3",
    "Data/blue-paldea-campaign-android/Map8062.rxdata"=>"74f7f17e8f4e13764e5a4b1b432279abeb1e8543dbe4718e4e47988de9eaee35",
    "Data/blue-paldea-integrated-qa/Mapas.rb"=>"17bdbc875051d0fc9e3d6b07234e23d99752367c3ebbf4c2f9969ea875bce0f8"
  }.freeze
  def self.art_row(ev)
    return nil unless ev.is_a?(Game_Event)
    r=ROWS[[ev.map_id,ev.id]]
    return nil unless r && ev.name==r[2] && [ev.x,ev.y]==r[0,2]
    raw=ev.instance_variable_get(:@event)
    return nil unless raw && raw.id==ev.id && raw.name==r[2] && [raw.x,raw.y]==r[0,2] && raw.pages.length==1
    p=ev.instance_variable_get(:@page)
    return nil unless p && p.equal?(raw.pages.first) && p.trigger==0 && p.through==false &&
      ev.trigger==0 && ev.through==false && ev.instance_variable_get(:@character_name)==""
    g=p.graphic
    return nil unless g.tile_id==0 && g.character_name=="" && g.character_hue==0 &&
      g.direction==2 && g.pattern==0 && g.opacity==255 && g.blend_type==0
    c=p.condition
    return nil unless c && !c.switch1_valid && !c.switch2_valid && !c.variable_valid && !c.self_switch_valid
    return nil unless p.list.equal?(ev.list) && p.list.map{|cmd|[cmd.code,cmd.parameters]}==[[355,[r[3]]],[0,[]]]
    r
  end
  # Native digest preferred; JoiPlay-safe sealed crypto fallback if unavailable.
  def self.sha256_file(path)
    return nil unless File.file?(path)
    if defined?(Digest::SHA256)
      begin
        value=Digest::SHA256.file(path).hexdigest
        return value.downcase if value.is_a?(String) && value.match?(/\A[0-9a-fA-F]{64}\z/)
      rescue StandardError,ScriptError,NotImplementedError
        # Android can lack digest's native extension.
      end
    end
    if defined?(BlueMapIDKalosStartSeal) && BlueMapIDKalosStartSeal.respond_to?(:crypto)
      crypto=BlueMapIDKalosStartSeal.crypto
      value=crypto.sha256(File.binread(path)) if crypto && crypto.respond_to?(:sha256)
      return value.downcase if value.is_a?(String) && value.match?(/\A[0-9a-fA-F]{64}\z/)
    end
    nil
  rescue StandardError,ScriptError,NotImplementedError
    nil
  end

  def self.raw_pins_match?
    RAW_PINS.all?{|path,pin|sha256_file(path)==pin}
  rescue StandardError,ScriptError
    false
  end
  def self.png_valid?(name)
    dims=DIMENSIONS[name];pin=ASSET_PINS[name]
    return false unless dims && pin && pin.match?(/\A[0-9a-f]{64}\z/)
    path="Graphics/Characters/#{name}.png"
    return false unless File.file?(path)
    data=File.binread(path,29)
    return false unless data.bytesize==29 && data.bytes[0,8]==[137,80,78,71,13,10,26,10] &&
      data.byteslice(12,4)=="IHDR" && data.byteslice(16,8).unpack("NN")==dims &&
      data.getbyte(24)==8 && data.getbyte(25)==6
    sha256_file(path)==pin
  rescue StandardError,ScriptError
    false
  end
  def self.assets_ready?
    ASSET_PINS.keys.sort==DIMENSIONS.keys.sort && DIMENSIONS.keys.all?{|name|png_valid?(name)}
  end
  def self.asset_ready?(name)
    @verified_assets && @verified_assets[name]==true
  end
  def self.with_render_scope(ev,row)
    prev=@render_scope
    @render_scope=[ev,row].freeze
    begin
      yield
    ensure
      @render_scope=prev
    end
  end
  def self.render_name(ev)
    s=@render_scope
    return nil unless s && s[0].equal?(ev) && asset_ready?(s[1][4])
    s[1][4]
  end
  # Only during the exact renderer's refresh is the visual asset returned.
  # Outside that stack, original blank character_name remains blank so the native
  # passability/collision/condition/interaction logic sees precisely the old event.
  module EventGraphicView
    def character_name
      value=super
      return value unless value==""
      MapIDPaldeaEventArt.render_name(self) || value
    end
  end
  module RenderPatch
    def refresh_graphic(*args,&block)
      ev=@character
      row=MapIDPaldeaEventArt.render_row(ev)
      return super unless row && MapIDPaldeaEventArt.asset_ready?(row[4])
      MapIDPaldeaEventArt.with_render_scope(ev,row){super}
    end
  end
  def self.install!
    return true if @installed
    return false unless defined?(Game_Event) && defined?(Sprite_Character) &&
      raw_pins_match? && assets_ready?
    @verified_assets=DIMENSIONS.keys.to_h{|name|[name,true]}.freeze
    Game_Event.prepend(EventGraphicView)
    Sprite_Character.prepend(RenderPatch)
    @installed=true
  end
  def self.installed?; @installed==true; end
  module Boot
    def note(message)
      result=super
      if message.to_s.start_with?("PALDEA_FASTBOOT_FINISH")
        ok=MapIDPaldeaEventArt.install!
        Paldea02.note("MAPID_EVENT_ART_PALDEA #{ok ? 'READY' : 'SKIPPED_SOURCE_ASSETS'}")
      end
      result
    end
  end
  def self.install_boot!
    Paldea02.singleton_class.prepend(Boot) unless Paldea02.singleton_class.ancestors.include?(Boot)
  end
end

