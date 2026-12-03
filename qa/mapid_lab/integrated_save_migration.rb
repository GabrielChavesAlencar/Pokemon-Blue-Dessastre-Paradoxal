# Disposable migration witness. Never accepts a user-supplied save.
module BlueMapIDIntegratedMigration
  def self.need(ok, msg); raise msg unless ok; end
  def self.dir(path)
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,path.freeze)
  end
  def self.state(id)
    need([$game_map.map_id,$game_player.x,$game_player.y]==[id,6,9] &&
         [$game_map.width,$game_map.height]==@dimensions &&
         [$PokemonGlobal.pokecenterMapId,$PokemonGlobal.pokecenterX,$PokemonGlobal.pokecenterY]==[id,6,9] &&
         $game_self_switches[[id,1,"A"]] && !$game_self_switches[[id==276 ? 598 : 276,1,"A"]] &&
         $player.money==731 && $player.party.map { |p| [p.species,p.level] }==[[:BULBASAUR,20]] &&
         $bag.quantity(:POTION)==2,"anonymous Diner identity or state differs")
  end
  def self.place(id)
    $map_factory.setup(id)
    $game_player.moveto(6,9)
    need($game_map.events.key?(1),"expected Diner event absent")
    pbSetPokemonCenter
  end
  def self.run
    root=File.realpath(ENV.fetch("BLUE_MAPID_KR05A_ROOT"))
    nonce=ENV.fetch("BLUE_MAPID_KR04D_NONCE")
    phase=ENV.fetch("BLUE_MAPID_KR05A_PHASE")
    slot="Blue MapID Lab Synthetic"
    need(File.basename(root)=="blue-mapid-im02-profile" && nonce.match?(/\A[0-9a-f]{24}\z/),"invalid QA identity")
    saves,candidate=%w[mapid-w06-model-integrated-saves candidate].map { |n| File.realpath(File.join(root,n)) }
    need([saves,candidate].all? { |p| File.dirname(p).downcase==root.downcase },"non-disposable slot")
    dir(saves)
    path=SaveData.get_full_path(slot)
    need(File.dirname(path)==saves && File.basename(path)==slot+".rxdata" &&
         BlueRegionStart.kanto_integrated? && BlueKantoPilot.kanto_map_id(125)==598 &&
         BlueKantoPilot.kanto_map_id(5)==276 && load_data("Data/MapInfos.rxdata").size==990,
         "not the owned integrated Diner/Pallet fixture")
    diner=load_data("Data/Map598.rxdata")
    @dimensions=[diner.width,diner.height]
    legacy=load_data("Data/Map276.rxdata")
    if phase=="reload"
      need([legacy.width,legacy.height]!=@dimensions,"Pallet not restored before reload")
    else
      need(File.binread("Data/Map276.rxdata")==File.binread("Data/Map598.rxdata"),"legacy Diner fixture missing")
    end
    id=276
    if phase=="seed"
      need(!File.exist?(path) && BlueRegionStart.request_initial("KANTO"),"unclean QA slot")
      Game.start_new
      place(id)
      $player.party.replace([Pokemon.new(:BULBASAUR,20)])
      $player.money=731
      need($bag.add(:POTION,2),"anonymous bag setup failed")
      $game_self_switches[[id,1,"A"]]=true
      state(id)
      need(Game.save(slot,safe:true),"legacy fixture save failed")
    else
      need(File.file?(path) && !File.symlink?(path) && File.size(path).between?(100,4_000_000),"unsafe QA slot")
      expected=ENV.fetch("BLUE_MAPID_QA_SLOT_SHA")
      require "digest"
      need(Digest::SHA256.file(path).hexdigest==expected,"native save bytes changed before reload")
      data=SaveData.read_from_file(path)
      need(data.is_a?(Hash),"unexpected native save data")
      SaveData.mark_values_as_unloaded
      Game.load(data)
      id=598 if phase=="reload"
      state(id)
      case phase
      when "translate"
        $game_self_switches[[276,1,"A"]]=false
        id=598
        place(id)
        $game_self_switches[[id,1,"A"]]=true
        state(id)
        dir(candidate)
        need(!File.exist?(SaveData.get_full_path(slot)) && Game.save(slot,safe:true),"candidate save failed")
      when "reload","restored"
        need($game_map.events.key?(1),"native Diner event missing on cold reload")
      else
        raise "unexpected migration phase"
      end
    end
    File.binwrite(File.join(root,phase+".txt"),[nonce,phase,id,6,9].join(","))
  end
end
