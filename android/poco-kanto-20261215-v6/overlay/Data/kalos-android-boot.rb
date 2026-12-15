module BlueKalosAndroidBoot
  ROOT="/storage/emulated/0/Download/BlueMapID-Android-Kalos-QA-20261213-1530".freeze
  def self.owned?
    RUBY_PLATFORM.match?(/(?:^|-)linux-android(?:-|$)/) && !File.symlink?(ROOT) &&
      File.identical?("Data/Scripts.rxdata",File.join(ROOT,"Data/Scripts.rxdata")) && !File.symlink?("UserData") &&
      File.identical?(System.data_directory,File.join(ROOT,"UserData")) &&
      File.identical?(SaveData::SAVE_DIR,File.join(ROOT,"UserData"))
  rescue StandardError
    false
  end
  def self.run
    raise "Kalos save path was not isolated" unless owned?
    require_rows = [SaveData::FILE_PATH,SaveData.get_backup_file_path,SaveData.get_full_path(SaveData::OLD_SAVE_SLOT)]
    SaveData.each_slot{|slot| require_rows << SaveData.get_full_path(slot)}
    unless require_rows.all?{|p| File.identical?(File.dirname(p),File.join(ROOT,"UserData"))}
      raise "Kalos slot escaped the test folder"
    end
    [
      ["BlueKalosOpening","KalosOpeningStory.rb"],["BlueKalosOpeningBattle","KalosOpeningBattle.rb"],
      ["BlueKalosPostViola","KalosPostViola.rb"]
    ].each{|const,file| load "Data/kalos-android-"+file unless Object.const_defined?(const,false)}
    load "Data/blue-mapid-kalos-r05-stage/KalosCamphrier.rb"
    load "Data/blue-mapid-kalos-first-journey/KalosFirstJourney.rb"
    load "Data/blue-mapid-kalos-santalune-gym/KalosSantaluneGym.rb"
    load "Data/kalos-local-digest.rb"
    load "Data/kalos-local-seal.rb"
    load "Data/kalos-local-start.rb"
    BlueMapIDLabRegionalStart.singleton_class.prepend(BlueKalosFirstJourney::Identity) unless
      BlueMapIDLabRegionalStart.singleton_class.ancestors.include?(BlueKalosFirstJourney::Identity)
    galar_loader = "Data/blue-galar-android-preview.rb"
    raise "Galar preview loader differs" unless BlueMapIDKalosStartSeal.crypto.sha256(File.binread(galar_loader)) == "8be7e874d11db7bd37d2ad7d8c66295c52468f98f1225b3209cb744380494615"
    alola_loader = "Data/blue-alola-shared-android.rb"
    raise "Alola loader differs" unless BlueMapIDKalosStartSeal.crypto.sha256(File.binread(alola_loader)) == "d080798bf91b6d565771311865ab5fa2858eba38f5b6b8a2eae6015d11c1a1b7"
    load alola_loader
    load galar_loader
    BlueGalarAndroidPreview.bind!
    raise "Kalos file or actor seal rejected" unless BlueMapIDKalosStartSeal.bind!(File.binread("Data/kalos-local-seal-sha256.txt"))
    port_loader = "Data/blue-kalos-android-port/KalosAndroidPort.rb"
    port_crypto = BlueMapIDKalosStartSeal.crypto
    raise "Android Kalos port loader differs" unless port_crypto &&
      port_crypto.sha256(File.binread(port_loader)) == "dd0fd89f7187e37236ad388d45afff3c2e0414961261171b6e4b3eedb9c83b9b"
    load port_loader
    BlueKalosAndroidPort.install!("96ae64544c30f5638a09ad1630c41ebc30db4631bf58caba3b293c1ce8cb03e7")
    laverre_apron = "Data/blue-mapid-poco-evening/LaverreApron.rb"
    if File.file?(laverre_apron) && !File.symlink?(laverre_apron) && port_crypto.sha256(File.binread(laverre_apron)) == "6657110fc46bdd34cb2debb4449d2d3beac4b279347f2b8900a85e132eb611f2"
      load laverre_apron
      # Replaced by the scoped native Laverre repair.
    end
    load "Data/kalos-android-travel.rb"
    BlueGalarAndroidVisit.bind!
    BlueAlolaSharedAndroid.bind!
    flash_loader = "Data/blue-mapid-kanto-flash/BlueAndroidKantoFlash.rb"
    if File.file?(flash_loader) && !File.symlink?(flash_loader) && File.size(flash_loader) <= 64_000 && BlueMapIDKalosStartSeal.crypto.sha256(File.binread(flash_loader)) == "fa4aa370e3151472a33eec97b3f02f487cef53452984c26993a2bdeee1a11ea1"
      load flash_loader
      BlueAndroidKantoFlash.install!
    end
    kalos_repair = "Data/blue-poco-kalos-repair/Repair.rb"
    if File.file?(kalos_repair) && !File.symlink?(kalos_repair) && port_crypto.sha256(File.binread(kalos_repair)) == "f6baca4620af00ddcaddd9398c5fb2d799cdc85681148ba991d44c306727de5c"
      load kalos_repair
      BluePocoKalosRepair.bind!(port_crypto, "7fce77087cea79353085952907013ee2dd1aaa4475f8317935c031a40816a4b6")
    end
    kanto_west="Data/blue-kanto-west-south/WestSouth.rb"
    if File.file?(kanto_west) && !File.symlink?(kanto_west) && port_crypto.sha256(File.binread(kanto_west))=="8af5484a1853101ce7734e279c3e90edac5d2ef33c945be55504f571cfa7c1a8"
      begin
        load kanto_west
        raise "Kanto west/south input seal" unless BlueKantoWestSouth.bind!(port_crypto, "5327298f52d5035e72d7191d1ff43e9eb164047950f05248647a40d16d35a3d7", "4b3248774808b1dec43aec176334bc6774c3c8b26cebd688d2e69d2aab5ed875")
      rescue StandardError, ScriptError => kanto_issue
        File.binwrite("Data/blue-kanto-west-south/boot-error.txt",kanto_issue.full_message)
      end
    end
    load "Data/kalos-android-title.rb"
    begin
      unova_crypto=port_crypto
      unova_code="Data/blue-unova-poco/Opening.rb"
      unova_pins="Data/blue-unova-poco/Pins.rxdata"
      raise "Unova module integrity" unless unova_crypto.sha256(File.binread(unova_code))=="483cb77a0c46b7d203ed71ae615c3c27f0d2332c4b4dc3635db175b5a9015082" &&
        unova_crypto.sha256(File.binread(unova_pins))=="b3a52ebd9de6386c4e3ccc822a9ad90523007ed395e07fb39663021000082339"
      load unova_code
      BluePocoUnovaOpening.bind!(unova_crypto)
      File.binwrite("Data/blue-unova-poco/status.txt","UNOVA_SEVEN_MAPS_BOUND native=true\n")
    rescue StandardError, ScriptError => unova_error
      File.binwrite("Data/blue-unova-poco/status.txt","UNOVA_UNAVAILABLE " + unova_error.class.to_s + ": " + unova_error.message + "\n")
    end
    if defined?(BluePocoUnovaOpening) && BluePocoUnovaOpening.ready?
      begin
        code="Data/blue-decades-poco/Graphics.rb"
        raise "Decades module integrity" unless port_crypto.sha256(File.binread(code))=="d2bcf0e64724030ddf908d47a3cad7cc5fd60d94fcfbc80ed278ceb60f489144"
        load code
        BluePocoDecadesGraphics.bind!(port_crypto,"5780df79f6ed994e595df220ecac7cfc70f3c0e90cd75f4689aff106a45c0966")
        File.binwrite("Data/blue-decades-poco/status.txt","DECADES_206_COMPACT_BOUND\n")
      rescue StandardError, ScriptError => error
        File.binwrite("Data/blue-decades-poco/status.txt","DECADES_UNAVAILABLE "+error.class.to_s+": "+error.message+"\n")
      end
    end
    unless defined?(BlueKalosFieldAudio)
      load "Data/blue-mapid-kalos-field-audio/KalosFieldAudio.rb"
    end
    BlueKalosFieldAudio.install
    # Scoped POCO soundtrack/encounter patch; the base boot remains authoritative.
    av_status=[]
    begin
      av_path="Data/blue-mapid-poco-av/AudioCues.rb"
      raise IOError, 'AV payload failed SHA check' unless File.file?(av_path) && !File.symlink?(av_path) && port_crypto.sha256(File.binread(av_path)) == 'e7fc9dbb0fdc05aa041eff4c1d2f03dfac3162339e17f6e2550d0d987fc1588f'
      load av_path
      av_path="Data/blue-mapid-poco-av/Audio.rb"
      raise IOError, 'AV payload failed SHA check' unless File.file?(av_path) && !File.symlink?(av_path) && port_crypto.sha256(File.binread(av_path)) == 'c1ad10d7b8d83dcb4acdf68444955bf62ea60beb6f35a0d37bf4f8992de32caf'
      load av_path
      av_status << (BluePocoOriginalAudio.install! == true ? 'music:ready' : 'music:not_ready')
    rescue StandardError, ScriptError => error
      av_status << 'music:failed:' + error.class.to_s
    end
    begin
      av_path="Data/blue-mapid-poco-av/Encounters.rb"
      raise IOError, 'AV payload failed SHA check' unless File.file?(av_path) && !File.symlink?(av_path) && port_crypto.sha256(File.binread(av_path)) == '7d42614dd0cf34fe34f990c7f718667f0f9a2eb017e73a5cc21f77ea79b1f28c'
      load av_path
      av_status << (BluePocoPreviewWild.install! == true ? 'wild:ready' : 'wild:not_ready')
    rescue StandardError, ScriptError => error
      av_status << 'wild:failed:' + error.class.to_s
    end
    begin
      File.binwrite('Data/blue-mapid-poco-av/runtime-status.txt', av_status.join("\n")+"\n")
    rescue SystemCallError, IOError
    end

    if defined?(BluePocoUnovaOpening) && BluePocoUnovaOpening.ready?
      begin
        {"Data/blue-unova-poco/BattleAudio.rb"=>"6b14b544a4eab650df26341d84df488221f01938de536bfdf6e51b1ae304db5c",
        "Audio/BGM/Blue_BW1_114.ogg"=>"fa5c4a8c5370dbb200bb205fae694e1639acc749605af56ef0641839f261d72c",
        "Audio/BGM/Blue_BW1_115.ogg"=>"2fb6da34d67bfdd733a85038235f13451778726dff4ede9f4a4403db5af55d31",
        "Audio/BGM/Blue_BW1_126.ogg"=>"0462fece787580f256b6478c630aec07700825331396e6d582edc4678595111d",
        "Audio/BGM/Blue_BW1_127.ogg"=>"3bf9423e757b4364afa35cdec6708ac16f9b180e3e3a9aa95fe2451154d0e980"}.each do |battle_path,battle_pin|
          raise "Unova battle resource mismatch" unless File.file?(battle_path) &&
            !File.symlink?(battle_path) && port_crypto.sha256(File.binread(battle_path))==battle_pin
        end
        load "Data/blue-unova-poco/BattleAudio.rb"
        raise "Unova battle resolver missing" unless BluePocoUnovaBattle.install!
        File.binwrite("Data/blue-unova-poco/battle-status.txt","UNOVA_BW1_BATTLE_RESOLVER_READY\n")
      rescue StandardError, ScriptError => battle_error
        File.binwrite("Data/blue-unova-poco/battle-status.txt","UNOVA_BATTLE_UNAVAILABLE "+battle_error.class.to_s+": "+battle_error.message+"\n")
      end
    end
    raise "Kalos title start unavailable" unless BlueKantoTitle.mapid_new_game_ready?(:kalos)
    # Independently expose the authenticated New Game start. A failed travel
    # probe stays closed at the native NPC and can be retried after the world loads.
    state = BlueRegionTravel.kalos_points ? "KALOS_TITLE_AND_NPC_REGISTERED_NO_PLAY_PROOF" : "KALOS_NEW_GAME_REGISTERED_NPC_PENDING"
    File.binwrite("Data/kalos-android-boot.txt",state+"\n")
    EventHandlers.add(:on_enter_map,:kalos_android_native_witness,proc do |_old|
      next unless BlueKalosAndroidBoot.owned? && $game_map && $game_player
      native = [$game_map.map_id,$game_player.x,$game_player.y]
      File.open("Data/kalos-android-native-maps.txt","a"){|file|file.puts(native.join(","))}
    end)

  end
end
BlueKalosAndroidBoot.run
