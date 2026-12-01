# Executed only as Main of a separate disposable generator, never by the normal launcher.
module BlueMapIDContinueFixture
  def self.need(ok,note); raise note unless ok; end

  def self.run
    root=File.realpath(ENV.fetch("BLUE_MAPID_FIXTURE_ROOT"))
    nonce=ENV.fetch("BLUE_MAPID_FIXTURE_NONCE")
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.basename(root)=="fixture-profile" &&
         File.realpath(Dir.pwd)==File.realpath(File.join(File.dirname(root),"fixture-runtime")) &&
         File.binread(File.join(root,".blue-mapid-fixture-lease"))==nonce,"wrong private generation lease")
    scratch=File.realpath(File.join(root,"saves"))
    need(File.dirname(scratch).downcase==root.downcase && Dir.empty?(scratch),"wrong private save root")
    Game.initialize
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,scratch.freeze)
    need(SaveData::MANUAL_SLOTS.first=="File A" && Settings::LANGUAGES.size<=1,"unexpected native slot or language")
    Game.set_up_system
    start=[$data_system.start_map_id,$data_system.start_x,$data_system.start_y]
    need(start==[1,9,7],"donor boot checkpoint changed")
    target=Integer(ENV.fetch("BLUE_MAPID_FIXTURE_MAP"))
    need([32,1000].include?(target),"unexpected disposable checkpoint")
    if target==1000
      info=load_data("Data/MapInfos.rxdata")
      need(info[1000]&.name=="Blue MapID Lab 1000" && !info[0] && !info[999] &&
           File.file?("Data/Map1000.rxdata"),"missing exact additive high profile")
      native=load_data("Data/Map1000.rxdata")
      need(native.data[6,13,0]==904 && native.data[19,14,0]==904,"generator is not running witness A")
    end
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[target,12,16]
    Game.start_new
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=start
    $player.name="Lab#{nonce[0,4]}"
    $player.party << Pokemon.new(:HAWLUCHA,21)
    need($bag.add(:POTION,2) && [$game_map.map_id,$game_player.x,$game_player.y]==[target,12,16] &&
         $game_map.passable?(12,16,2,$game_player),"wrong original map checkpoint")
    slot=SaveData.get_full_path("File A")
    need(!File.exist?(slot) && Game.save("File A",safe:true),"native File A generation failed")
    data=SaveData.read_from_file(slot)
    trainer=data[:player]
    player=data[:game_player]
    need(SaveData.valid?(data) && data[:map_factory].map.map_id==target &&
         [player.x,player.y]==[12,16] && trainer.name=="Lab#{nonce[0,4]}" && trainer.save_slot=="File A" &&
         trainer.party.length==1 && trainer.party[0].species==:HAWLUCHA && trainer.party[0].level==21,
         "generated native slot did not round trip")
    need(data[:global_metadata].safesave,"native slot lost safe reload flag")
    if target==1000
      saved_map=data[:map_factory].map.data
      need(saved_map[6,13,0]==904 && saved_map[19,14,0]==904,"serialized slot lost A witness")
    end
    marker=(target==1000 ? "serialized-A" : "original")
    File.binwrite(File.join(root,"generated.txt"),[nonce,"File A",target,12,16,trainer.name,"HAWLUCHA",21,marker].join(","))
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueMapIDContinueNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueMapIDContinueNoModal)
  PluginManager.runPlugins
  BlueMapIDContinueFixture.run
rescue Exception => e
  warn "#{e.class}: #{e.message}"
  warn Array(e.backtrace).first(5).join("\n")
  exit! 1
end
exit
