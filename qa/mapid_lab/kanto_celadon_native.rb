# Anonymous, disposable stock-engine QA. Never reads a user slot.
module KantoCeladonNativeSave
  SLOT="Blue MapID Lab Synthetic"
  def self.need(ok,msg); raise msg unless ok; end
  def self.position; [$game_map.map_id,$game_player.x,$game_player.y]; end
  def self.home; [$PokemonGlobal.pokecenterMapId,$PokemonGlobal.pokecenterX,$PokemonGlobal.pokecenterY]; end
  def self.use_dir(path)
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,path.freeze)
  end
  def self.event(map,id,label,x,y)
    need(!map.events.key?(id),"unexpected marker event exists")
    e=RPG::Event.new(x,y)
    e.id=id
    e.name=label
    map.events[id]=e
  end
  def self.add_marker(id,disk=false)
    file=format("Data/Map%03d.rxdata",id)
    map=load_data(file)
    need([map.width,map.height]==[20,15],"not original Diner dimensions")
    event(map,disk ? 44 : 1,disk ? "KR03b disk-only Diner" : "KR03b Diner door identity",disk ? 7 : 6,disk ? 9 : 10)
    save_data(map,file)
  end
  def self.assert_state(id,has_disk)
    need(position==[id,6,9] && home==[id,6,9],"Diner position/healing mismatch")
    need([$game_map.width,$game_map.height]==[20,15] &&
      $game_map.events[1]&.name=="KR03b Diner door identity","Diner terrain/event mismatch")
    marker=$game_map.events[44]
    need(has_disk ? marker && marker.name=="KR03b disk-only Diner" && [marker.x,marker.y]==[7,9] : marker.nil?,
      "Diner map was not restored from its newer disk file")
    other=id==276 ? 598 : 276
    need($game_self_switches[[id,1,"A"]] && !$game_self_switches[[other,1,"A"]],"wrong self-switch owner")
    need($player.money==731 && $player.party.length==1 && $player.party[0].species==:HAWLUCHA &&
      $player.party[0].level==21 && $bag.quantity(:POTION)==2,"unrelated state changed")
  end
  def self.open_slot(path)
    need(File.file?(path) && !File.symlink?(path) && File.size(path).between?(100,4_000_000),"invalid private synthetic slot")
    data=SaveData.read_from_file(path)
    need(data.is_a?(Hash),"unexpected native file structure")
    SaveData.mark_values_as_unloaded
    Game.load(data)
  end
  def self.run
    root=File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
    phase=ENV.fetch("BLUE_MAPID_MODE")
    nonce=ENV.fetch("BLUE_MAPID_NONCE")
    saves=File.realpath(File.join(root,"mapid-w06-model-native-saves"))
    candidate=File.realpath(File.join(root,"candidate"))
    need([saves,candidate].all? { |path| File.dirname(path).downcase==root.downcase } &&
      nonce.match?(/\A[0-9a-f]{24}\z/),"not a disposable private QA slot")
    Game.initialize
    use_dir(saves)
    need(Settings::LANGUAGES.size<=1,"unhandled language selector")
    Game.set_up_system
    slot=SaveData.get_full_path(SLOT)
    case phase
    when "old"
      need(!File.exist?(slot),"synthetic slot already exists")
      add_marker(276)
      add_marker(598)
      $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[276,6,9]
      Game.start_new
      $player.money=731
      $player.party << Pokemon.new(:HAWLUCHA,21)
      need($bag.add(:POTION,2),"stock bag setup did not work")
      $game_self_switches[[276,1,"A"]]=true
      pbSetPokemonCenter
      assert_state(276,false)
      need(Game.save(SLOT,safe:true),"stock legacy save failed")
    when "translate"
      open_slot(slot)
      assert_state(276,false)
      entries=$game_self_switches.instance_variable_get(:@data)
      need(entries=={[276,1,"A"]=>true},"unexpected synthetic switch keys")
      entries.clear
      $map_factory.setup(598)
      $game_player.moveto(6,9)
      $game_self_switches[[598,1,"A"]]=true
      pbSetPokemonCenter
      assert_state(598,false)
      use_dir(candidate)
      need(!File.exist?(SaveData.get_full_path(SLOT)) && Game.save(SLOT,safe:true),"staged native save failed")
      add_marker(598,true) # Deliberately after save serialization.
    when "reload","restored"
      map=load_data("Data/Map276.rxdata")
      expected=phase=="reload" ? [50,20] : [20,15]
      need([map.width,map.height]==expected,"competing Map276 file or rollback not installed")
      open_slot(slot)
      assert_state(phase=="reload" ? 598 : 276,phase=="reload")
      $scene.createSpritesets
      Graphics.transition(0)
    else
      raise "unknown synthetic phase"
    end
    File.binwrite(File.join(root,phase+".txt"),[nonce,phase,*position,*home].join(","))
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module KantoCeladonNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(KantoCeladonNoModal)
  PluginManager.runPlugins
  KantoCeladonNativeSave.run
rescue Exception => e
  msg=([e.class.to_s,e.message]+Array(e.backtrace).first(8)).join("\n")
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"stage.txt"),msg)
  warn msg
  exit! 1
end
exit
