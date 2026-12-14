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
    BlueKalosAndroidPort.install!("b195e25034f6936c9316b5bf9d20d3867f744dfe75b69b8fa8019efbfb1515fa")
    load "Data/kalos-android-travel.rb"
    BlueGalarAndroidVisit.bind!
    BlueAlolaSharedAndroid.bind!
    load "Data/kalos-android-title.rb"
    unless defined?(BlueKalosFieldAudio)
      load "Data/blue-mapid-kalos-field-audio/KalosFieldAudio.rb"
    end
    BlueKalosFieldAudio.install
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
