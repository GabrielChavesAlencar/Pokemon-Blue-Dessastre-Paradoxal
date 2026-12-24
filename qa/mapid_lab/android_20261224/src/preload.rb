module Input
  module Controller
    def self.connected?
      false
    end

    def self.name
      ""
    end

    def self.power_level
      :UNKNOWN
    end

    def self.axes_left
      [0.0, 0.0]
    end

    def self.axes_right
      [0.0, 0.0]
    end

    def self.axes_trigger
      [0.0, 0.0]
    end

    def self.raw_button_states
      []
    end

    def self.raw_axes
      []
    end

    def self.pressex?(button)
      false
    end

    def self.triggerex?(button)
      false
    end

    def self.repeatex?(button)
      false
    end

    def self.releaseex?(button)
      false
    end

    def self.repeatcount(button)
      0
    end

    def self.timeex?(button)
      0.0
    end
  end
end

# Perfil da instalação integrada do MapID no POCO.
# O plugin de saves fornece os oito slots, três automáticos e nomes de backups.
module BlueMapIDPlayerProfile
  module Paths
    def get_full_path(slot)
      # O módulo de backup de D reserva este intervalo e confere seu próprio prefixo.
      return super if slot.is_a?(String) && /\ABackup9\d{8}\z/.match?(slot)
      unless slot.is_a?(String) && !slot.empty? && !/[\\\/\0\r\n]/.match?(slot)
        raise ArgumentError, "Nome de arquivo de save inválido"
      end
      path = BlueMapIDPlayerProfile.original_path.call(slot)
      unless File.dirname(path) == SaveData::SAVE_DIR && !File.symlink?(path)
        raise "Caminho de save fora do perfil"
      end
      path
    end
  end

  class << self
    attr_reader :original_path
    def remember_native_profile
      @original_path ||= SaveData.method(:get_full_path)
      @manual ||= SaveData::MANUAL_SLOTS
      unless @manual == ('A'..'H').map { |letter| "File #{letter}" } &&
          SaveData::AUTO_SLOTS == ['Auto 1', 'Auto 2', 'Auto 3']
        raise "Slots do MapID incompatíveis"
      end
    end

    def activate
      unless File.realpath('.') == Paldea02::ROOT &&
          File.identical?(SaveData::SAVE_DIR, File.join(Paldea02::ROOT, 'UserData'))
        raise "Pasta de saves do MapID divergente"
      end
      SaveData.send(:remove_const, :MANUAL_SLOTS)
      SaveData.const_set(:MANUAL_SLOTS, @manual)
      SaveData.singleton_class.prepend(Paths) unless SaveData.singleton_class.ancestors.include?(Paths)
      SaveData.send(:remove_const, :FILE_PATH)
      SaveData.const_set(:FILE_PATH, SaveData.get_full_path(SaveData::OLD_SAVE_SLOT).freeze)
      paths = []
      SaveData.each_slot do |slot|
        path = SaveData.get_full_path(slot)
        raise "Caminho de slot divergente" unless File.basename(path) == "#{slot}.rxdata"
        paths << path
      end
      raise "Conflito de slots" unless paths.uniq.length == 11
      Paldea02.note("MAPID_PLAYER_READY manual=A-H auto=1-3 available=#{paths.count { |p| File.file?(p) }}")
    end
  end

  module Start
    def start!
      BlueMapIDPlayerProfile.remember_native_profile
      super
      BlueMapIDPlayerProfile.activate
    end
  end
end

module Paldea02
  singleton_class.prepend(BlueMapIDPlayerProfile::Start) unless singleton_class.ancestors.include?(BlueMapIDPlayerProfile::Start)
end


# MapID POCO | 24-12-2026. One boot only. Full inputs, no persisted digests.
module MapIDBootWork
  LIMIT = 72 * 1024 * 1024
  class << self
    attr_accessor :kalos
    def begin_boot
      @cache={}
      @used=@hits=@calls=0
      @kalos=false
      @started=Time.now
      @early=false
      return unless RUBY_PLATFORM.include?("android") && File.executable?("/system/bin/toybox")
      @early = (native_early("abc".b)=="ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad" &&
        native_early((0..255).to_a.pack("C*")*256)=="7daca2095d0438260fa849183dfc67faa459fdf4936e1bc91eec6b281b27e4c2")
    end
    def native_early(bytes)
      out=IO.popen(["/system/bin/toybox","sha256sum"],"r+b") do |io|
        io.binmode
        io.write(bytes)
        io.close_write
        io.read(128)
      end
      return nil unless $? && $?.success? && out
      /\A([0-9a-f]{64})  -\n\z/.match(out)&.[](1)
    rescue StandardError, NotImplementedError
      nil
    end
    def cached(bytes)
      return yield unless @cache && bytes.is_a?(String) && bytes.bytesize>=128
      @calls+=1
      if value=@cache[bytes]
        @hits+=1
        return value.dup
      end
      value=yield
      if value && value.is_a?(String) && value.bytesize==64 && bytes.bytesize<=114_688 &&
         @used+bytes.bytesize<=LIMIT && @cache.size<9000
        @cache[bytes.dup.freeze]=value.dup.freeze
        @used+=bytes.bytesize
      end
      value
    end
    def early(bytes)
      return nil if !@early || !bytes.is_a?(String) || bytes.bytesize<2048
      native_early(bytes)
    end
    def finish
      return unless @cache
      @cache=nil
      @early=false
      Paldea02.note("MAPID_BOOT_MS #{((Time.now-@started)*1000).to_i} hits=#{@hits} calls=#{@calls} bytes=#{@used}")
    end
  end
  module BeforeKalos
    def sha256(bytes)
      return super(bytes) if MapIDBootWork.kalos && BluePocoBootDigest.instance_variable_get(:@active)
      MapIDBootWork.cached(bytes) { MapIDBootWork.early(bytes) || super(bytes) }
    end
  end
  module WithKalos
    def sha256(bytes)
      MapIDBootWork.kalos=true
      MapIDBootWork.cached(bytes) { super(bytes) }
    end
  end
end
module BlueMapIDHoennReleaseDigests
  singleton_class.prepend(MapIDBootWork::BeforeKalos)
end
module BluePocoBootDigest
  module CheckedNative
    prepend MapIDBootWork::WithKalos
  end
end

module MapIDKantoFlight
  # Arrival coordinates are the outdoor side of each map's real return event.
  LANDINGS = [
    [276,18,8], [281,26,27], [296,21,30], [309,22,20], [330,19,7],
    [352,6,6], [372,48,17], [385,25,36], [402,18,37]
  ].each(&:freeze).freeze
  def self.kanto?
    defined?(BlueKantoPilot) && BlueKantoPilot.kanto_current? &&
      defined?(BlueRegionalPolicy) && BlueRegionalPolicy.state&.fetch("current",nil)=="KANTO"
  end
  def self.offered?
    kanto? && $game_map && $game_map.metadata&.outdoor_map && $bag && $bag.has?(:HM02)
  end
  def self.destinations
    return [] unless offered? && $PokemonGlobal && $PokemonGlobal.visitedMaps
    LANDINGS.select do |row|
      $PokemonGlobal.visitedMaps[row[0]] && GameData::MapMetadata.try_get(row[0])&.outdoor_map
    end
  end
  def self.choose(pkmn=nil)
    return nil unless kanto?
    pkmn ||= BlueRegionalPolicy.compatible_pokemon(:FLY)
    return nil unless BlueRegionalPolicy.field_allowed?(:FLY,true,pkmn)
    return nil unless pkmn && offered? &&
      BlueRegionalPolicy.with_field(:FLY) { pbCanFly?(pkmn,true) }
    choices=destinations
    if choices.empty?
      pbMessage("Visite uma cidade de Kanto antes de usar Fly.".dup)
      return nil
    end
    labels=choices.map { |row| GameData::MapMetadata.get(row[0]).real_name.to_s.dup }
    labels << "Cancelar".dup
    index=pbMessage("Para onde quer voar?".dup,labels,labels.length)
    return nil unless index.is_a?(Integer) && index>=0 && index<choices.size
    target=choices.fetch(index)
    return nil unless destinations.include?(target)
    target.dup
  end
  module RegionScreen
    def pbStartFlyScreen(*args,**opts,&block)
      return super unless MapIDKantoFlight.kanto?
      MapIDKantoFlight.choose
    end
  end
  def self.install
    return if @installed
    PokemonRegionMapScreen.prepend(RegionScreen) unless PokemonRegionMapScreen.ancestors.include?(RegionScreen)
    MenuHandlers.add(:pause_menu,:mapid_kanto_fly,{
      "name"=>"Fly (HM02)", "order"=>25,
      "condition"=>proc { |*_| MapIDKantoFlight.offered? },
      "effect"=>proc do |menu|
        pkmn=BlueRegionalPolicy.compatible_pokemon(:FLY)
        menu.pbHideMenu
        target=MapIDKantoFlight.choose(pkmn)
        if !target || !pkmn || !MapIDKantoFlight.destinations.include?(target) ||
            BlueRegionalPolicy.field_result(:FLY,pkmn)!=:allowed
          menu.pbShowMenu
          menu.pbRefresh
          next false
        end
        from=$game_map.map_id
        menu.pbEndScene
        $game_temp.in_menu=false
        $game_temp.fly_destination=target.dup
        begin
          BlueRegionalPolicy.with_field(:FLY) { pbFlyToNewLocation(pkmn,:FLY) }
          Paldea02.note("MAPID_FLY_TRIP from=#{from} target=#{target.join(',')} reached=#{$game_map.map_id},#{$game_player.x},#{$game_player.y}")
        ensure
          $game_temp.fly_destination=nil
        end
        true
      end
    })
    @installed=true
    Paldea02.note("MAPID_FLIGHT_READY destinations=#{LANDINGS.size}")
  end
end

module MapIDKantoDecember
  SOURCE = {"Data/blue-kanto-rocket-qa/RocketCatalog.rb"=>"7b5a4e3eb173886279acf1bffeaa35e0ecddf6daf513d970100586a89988aa95","Data/blue-kanto-rocket-qa/RocketMount.rb"=>"db1d94e2a51c7a5de57ec5929f2af250219b8a1af605e672511af1f4bc541ccd","Data/blue-kanto-rocket-qa/RocketProgression.rb"=>"6900008318f0c4cb38d48cee2b5e0a4f216a29a030c9ab839c931e987c62df95"}.freeze
  ASSETS = {"Audio/BGM/Blue_Kanto_FRLG_41.ogg"=>"16796db2c7c9bd22568022448b7ffab02b4001b247c36eb562010aff6a382b2c","Audio/BGM/Blue_Kanto_FRLG_45.ogg"=>"47de1f927b4f215df7333ba987ecbf24036d84277e80793fdf97366fc8d6e773","Data/blue-kanto-rocket-qa/Map372.rxdata"=>"1c7ab15a9c366cf2afd6429425055b1279d11e4bd43bc1551b512ac17aa02f26","Data/blue-kanto-rocket-qa/Map658.rxdata"=>"ed2f2e2ac7958a4cf8276f92eba798b689806b2f6853f0da0d3c721e9bdd851f","Data/blue-kanto-rocket-qa/Map659.rxdata"=>"1703d16f6dcf00c597456a874bd301cfdcaad2ed879734edc3f39a3bdb2f6043","Data/blue-kanto-rocket-qa/Map660.rxdata"=>"081f75960c882a4994fcc97479caeacf46972a6edc06b4ba11a68d4e13f6d8b0","Data/blue-kanto-rocket-qa/Map661.rxdata"=>"21e202ea9ed55224d29fa8d4e117dba1271a07f129a13528ca8388ad489a69fc","Data/blue-kanto-rocket-qa/Map662.rxdata"=>"449b308938ac08f62a5961019ac6a76d5ceff7a6bea3267e9c6ad1269746675b","Data/blue-kanto-rocket-qa/Map663.rxdata"=>"03b4d3f2ac907590c818e958d1b5dacadf111514a897b9d463cf93880f21befd","Data/blue-kanto-rocket-qa/MapInfos.rxdata"=>"46796e413f4462d6b10a1ce5e25259e59eacc5ce1ed47a5e39207b6a7e9fb336","Data/blue-kanto-rocket-qa/tileset261.rxdata"=>"bf5c97c24cffc1df7d837ce40802fbbe9e36e781b0446a081f8d298f9b742526","Graphics/Autotiles/BlueKantoRocketFountainQA.png"=>"7109ecabbf6b4d96dc212a9a06f3261da24d034ab3e396ed5d6f4369bc2d0823","Graphics/Characters/BlueKantoRocket_Object_ball_12c9965e.png"=>"749ce201df023237c76a5a1621ff21aa474ae04f6f6cb50aa051e43afe10fc7d","Graphics/Characters/BlueKantoRocket_doors9_d6124143.png"=>"416d149301e3c06cabdc51755a45b73e20e5b0f93ea519296017326273bcceed","Graphics/Characters/BlueKantoRocket_elevatorwall_ff1c3cc3.png"=>"03da059a831fb0a5e326f272fb3f7f2978cf33c47fc707c16cf3f0dcf8629bee","Graphics/Characters/BlueKantoRocket_trainer_ROCKETBOSS_bf6ee1b4.png"=>"3eac0a452d2be719cfaba46e03025cf68b0aa84017b2dd1c65b0a9b6ba014bdc","Graphics/Characters/BlueKantoRocket_trainer_TEAMROCKET_M_3bfa9892.png"=>"03352084720a598903d28d95fbcdd5311171cb5e0e6b7a4a99f4989ff86ebc47","Graphics/Characters/BlueKantoRocket_transitionarrow_down_c8e00e56.png"=>"52458cb14851153f40cbb6f001b642ab7a702e2477d5692aba38b3c5a6a2f08c","Graphics/Tilesets/BlueKantoRocketInteriorQA.png"=>"4676b506cd3b59014056e99ed8517cc9116a28a8c15f0728a4a0a8eeabedc440"}.freeze
  def self.mount
    return if @bound
    raise "Game directory changed" unless BlueKalosAndroidBoot.owned? && BlueKalosAndroidBoot::ROOT==Paldea02::ROOT
    crypto=BlueMapIDKalosStartSeal.crypto
    SOURCE.each do |path,sha|
      raise "Kanto module changed: #{path}" unless File.file?(path) && !File.symlink?(path) &&
        crypto.sha256(File.binread(path))==sha
    end
    SOURCE.keys.each { |p| load p }
    rocket=BlueKantoRocketMount
    raise "Unexpected Kanto provider" unless rocket::ROOT=="/storage/emulated/0/Download/BlueMapID-Android-Kalos-QA-20261213-1530"
    rocket.send(:remove_const,:ROOT)
    rocket.const_set(:ROOT,Paldea02::ROOT)
    index=load_data("Data/MapInfos.rxdata")
    path="Data/blue-kanto-rocket-qa/MapInfos.rxdata"
    raw=File.binread(path)
    raise "Kanto map index changed" unless !File.symlink?(path) && crypto.sha256(raw)==ASSETS.fetch(path)
    private_index=Marshal.load(raw)
    raise "Kanto map ID in use" unless (658..663).all? { |mid| !index[mid] && private_index[mid] && !GameData::MapMetadata.exists?(mid) }
    (658..663).each { |mid| index[mid]=private_index[mid] }
    raise "Kanto maps could not be mounted" unless rocket.bind!(crypto,ASSETS)
    bank=rocket.instance_variable_get(:@bodies).dup
    bank["Data/MapInfos.rxdata"]=Marshal.dump(index).freeze
    rocket.instance_variable_set(:@bodies,bank.freeze)
    raise "Celadon continuation failed" unless rocket.install_continue_doors_17
    @bound=true
    Paldea02.note("MAPID_ROCKET_READY maps=658..663 trainers=13")
  end
  def self.restore_fly
    return unless defined?(BlueKantoRoute16Fly) && defined?(BlueKantoPilot) &&
      BlueKantoPilot.kanto_current? && $bag && $bag.respond_to?(:pockets)
    return unless $bag.pockets.any? { |p| p.is_a?(Array) && p.any? { |row| row.is_a?(Array) && row[0]==:HM02 } }
    result=BlueKantoRoute16Fly.normalize_fly_bag!($bag,GameData::Item)
    Paldea02.note("MAPID_FLY_POCKET ok=#{result} pocket=#{GameData::Item.get(:HM02).pocket}")
  end
  module RestoreGift
    def load(*args,**options,&blk)
      result=super
      MapIDKantoDecember.restore_fly
      result
    end
  end
  module FlyMessages
    # Essentials formats messages in place. The gift provider has frozen literals.
    def pbMessage(text,*args,**opts,&block)
      text=text.dup if text.is_a?(String) && text.frozen?
      super(text,*args,**opts,&block)
    end
    private :pbMessage
    def on_interact(event_id,event,expected)
      result=super
      Paldea02.note("FLY_RESULT #{result} count=#{$bag.quantity(:HM02)}")
      result
    end
  end
  module Log
    def note(message)
      super
      if message=="SYSTEM_READY"
        MapIDBootWork.begin_boot
      elsif message.start_with?("PALDEA_FASTBOOT_FINISH")
        begin
          MapIDKantoDecember.mount
        rescue StandardError,ScriptError => err
          Paldea02.fail_at("MAPID_KANTO_ERROR",err)
        end
        if defined?(BlueKantoRoute16Fly)
          BlueKantoRoute16Fly.singleton_class.prepend(MapIDKantoDecember::FlyMessages)
          Game.singleton_class.prepend(MapIDKantoDecember::RestoreGift)
          MapIDKantoFlight.install
        end
        MapIDBootWork.finish
      end
    end
    def fail_at(tag,err)
      if err.respond_to?(:event_message) && $game_map && [655,658,659,660,661,662,663].include?($game_map.map_id)
        note("MAPID_EVENT #{err.event_message.to_s.gsub(/[\r\n]+/,' ')[0,1450]}")
      end
      super
    end
  end
end
Paldea02.singleton_class.prepend(MapIDKantoDecember::Log)

