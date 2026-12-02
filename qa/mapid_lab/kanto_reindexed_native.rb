module KantoReindexedNative
  MARKER="MAPID_KANTO_KR04B_REINDEXED_178_NATIVE_LAVENDER_SEAM_AND_DOORS_OK"
  def self.need(ok,msg); raise msg unless ok; end
  def self.run
    nonce=ENV.fetch("BLUE_MAPID_KR04_NONCE")
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && !Dir.exist?("Data/../.git"),"not a disposable profile")
    # Follow the standard K05 probe's entry sequence. It loads stock compiled
    # data and then uses the original seam and door interpreter helpers.
    SaveData.initialize_bootup_values
    Game.start_new
    ids={5=>276,7=>278,86=>347,87=>348,93=>352,94=>353}
    actual=ids.keys.to_h { |src| [src,BlueKantoPilot.kanto_map_id(src)] }
    need(ids==actual,"runtime source IDs not matching the Lab mapping: #{actual.inspect}")
    need($data_system.start_map_id==278,"new game start retained legacy ID")
    need(GameData::MapMetadata.try_get(352) && GameData::MapMetadata.try_get(353),"remapped map metadata missing after compiler")
    need(!File.exist?("Data/Map604.rxdata") && !File.exist?("Data/Map609.rxdata"),"legacy occupied IDs unexpectedly present")
    $game_system.encounter_disabled=true
    $player.party.replace([Pokemon.new(:BULBASAUR,20)])
    lever=KantoK05CityNativeCheck
    seams=lever.cross!(348,352)
    need(seams.size==2 && seams[0].fetch("to")[0]==352 && seams[1].fetch("to")[0]==348,
         "remapped outdoor route not reciprocally traversed")
    landing=seams[0].fetch("to")[1,2]
    into=lever.door!(352,353,6,landing,[7,8])
    back=lever.door!(353,352,1,[7,8],[6,6])
    need(into && back && $game_map.map_id==352,"native Lavender Center did not return")
    File.binwrite("Data/blue-mapid-kr04b-native.txt","#{nonce},#{MARKER},348,352,353,352")
    puts MARKER
  end
end
