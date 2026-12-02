module KantoReindexedContinue
  SLOT="File A"
  MARKER="MAPID_KANTO_KR05A_CONTINUE_BUTTON_DINER_598_DISK_OK"
  def self.need(ok,why); raise why unless ok; end
  def self.write(name,value); File.binwrite(File.join(@root,name),[@nonce,value].join(",")); end
  module MenuObserver
    def pbChoose(commands,index)
      KantoReindexedContinue.need(index==0 && commands[index]==" <- File A -> ",
                                  "native Continue slot is not the first option")
      KantoReindexedContinue.write("ready.txt","native-load-menu,File A,0")
      selected=super
      KantoReindexedContinue.need(selected==index,"a different native menu option was selected")
      KantoReindexedContinue.write("selected.txt","native-selection,File A,0")
      selected
    end
  end
  def self.run
    @root=File.realpath(ENV.fetch("BLUE_MAPID_KR05A_ROOT"))
    @nonce=ENV.fetch("BLUE_MAPID_KR04D_NONCE")
    phase=ENV.fetch("BLUE_MAPID_KR05A_PHASE")
    need(File.basename(@root)=="blue-mapid-kr05a-profile" && @nonce.match?(/\A[0-9a-f]{24}\z/),"wrong QA ownership")
    saves=File.realpath(File.join(@root,"saves"))
    need(File.dirname(saves).downcase==@root.downcase,"not the disposable slot folder")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    slot=SaveData.get_full_path(SLOT)
    need(File.dirname(slot)==saves && File.basename(slot)=="File A.rxdata","incorrect native save slot")
    need(BlueRegionStart.kanto_integrated? && BlueKantoPilot.kanto_map_id(125)==598 &&
         BlueKantoPilot.kanto_map_id(5)==276,"wrong integrated Kanto catalog")
    if phase=="seed"
      need(Dir.empty?(saves) && BlueRegionStart.request_initial("KANTO"),"expected clean new-game test")
      Game.start_new
      $map_factory.setup(598)
      $game_player.moveto(6,9)
      $player.party.replace([Pokemon.new(:BULBASAUR,20)])
      $player.money=731
      need($bag.add(:POTION,2),"anonymous bag setup failed")
      $game_self_switches[[598,1,"A"]]=true
      need($game_map.map_id==598 && Game.save(SLOT,safe:true) && File.size(slot)>100,"native anonymous save failed")
      file="Data/Map598.rxdata"
      diner=load_data(file)
      need(!diner.events.key?(912) && diner.events.key?(1),"unexpected Diner events before disk witness")
      extra=RPG::Event.new(7,9)
      extra.id=912
      extra.name="KR05A fresh disk event"
      diner.events[912]=extra
      save_data(diner,file)
      write("seeded.txt","File A,598,6,9")
    elsif phase=="continue"
      need(File.file?(slot) && !File.symlink?(slot) && SaveData.get_newest_save_slot==SLOT,
           "fresh native menu must observe only File A")
      native=PokemonLoadScreen.instance_method(:pbStartLoadScreen).source_location
      selection=PokemonLoad_Scene.instance_method(:pbChoose)
      choose=selection.source_location
      stock_choose=selection.super_method&.source_location
      puts "KR05A menu provenance: start=#{native.inspect} choose=#{choose.inspect} stock=#{stock_choose.inspect}"
      need(native==["[Auto Multi Save] Auto Multi Save.rb",251] &&
           selection.owner==BlueKantoTitle::Scene &&
           choose==["[Blue Battle Presentation and Story] TitleKanto.rb",778] &&
           stock_choose==["[Auto Multi Save] Auto Multi Save.rb",187],
           "unexpected engine Continue chain: start=#{native.inspect} choose=#{choose.inspect} stock=#{stock_choose.inspect}")
      PokemonLoad_Scene.prepend(MenuObserver)
      $scene=Scene_DebugIntro.new
      $scene.main
      event=$game_map.events[912]
      need(File.read(File.join(@root,"selected.txt"))=="#{@nonce},native-selection,File A,0" &&
        [$game_map.map_id,$game_player.x,$game_player.y]==[598,6,9] &&
        event && event.name=="KR05A fresh disk event" && [event.x,event.y]==[7,9] &&
        $game_self_switches[[598,1,"A"]] && !$game_self_switches[[276,1,"A"]] &&
        $player.money==731 && $bag.quantity(:POTION)==2 &&
        $player.party.map(&:species)==[:BULBASAUR],"native Continue failed to reload disk identity and anonymous state")
      write("success.txt","#{MARKER},598,6,9")
      puts MARKER
      hold=System.uptime+0.7
      Graphics.update while System.uptime<hold
    else
      raise "unrecognized QA mode"
    end
  end
end
