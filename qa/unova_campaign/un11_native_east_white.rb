module BlueUnovaEasternWalkQA
  Q=BlueMapIDComposedQA
  def self.open?
    $blue_unova_east_permit==ENV.fetch("BLUE_MAPID_NONCE")
  end

  def self.closed(edge)
    Q.start_door(edge)
    it=Q.start_interpreter(edge.fetch("event"))
    expiry=System.uptime+5
    while it.running?
      it.update
      Q.require!(!$game_temp.player_transferring && System.uptime<expiry,"late route was available without postgame permission")
      Graphics.update if it.running?
    end
    Q.require!(Q.position==[edge.fetch("source"),*edge.fetch("threshold")],"blocked late door moved player")
    Q.step(4)
  end

  def self.prove(profile)
    slot=File.realpath(File.join(profile,"saves"))
    Q.require!(Dir.empty?(slot),"notes use only the disposable profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,slot.freeze)
    Game.initialize
    Game.set_up_system
    rows=load_data("Data/blue-unova-eastern-edges.dat")
    Q.require!(rows.size==13 && rows.flatten.map { |x| x.fetch("source") }.uniq.size==14,"wrong eastern connection set")
    world=load_data("Data/MapInfos.rxdata")
    Q.require!(world.size==221 && !world.key?(4002),"unexpected access to the opening maps")
    start=rows.first.last.fetch("arrival")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[4041,start[0]-1,start[1]]
    Game.start_new
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    closed(rows.first.first)
    closed(rows.first.first)
    $blue_unova_east_permit=ENV.fetch("BLUE_MAPID_NONCE")
    step=->(edge) {
      File.binwrite(File.join(profile,"stage.txt"),"#{edge.fetch("source")} to #{edge.fetch("destination")}")
      Q.cross(scene,edge).fetch("steps")
    }
    steps=[]
    rows.first(12).each do |go,_home|
      steps<<step.call(go)
      if go.fetch("destination")==4071
        bay,back=rows.last
        steps<<step.call(bay)
        deep=[31,16]
        begin
          Q.path_to(deep)
          raise "Undella Bay deep-water witness was accessible to walk"
        rescue RuntimeError=>e
          raise unless e.message.start_with?("Sem caminho no motor")
        end
        steps<<step.call(back)
      end
    end
    Q.require!(Q.position.first==4038,"White eastern walk did not reach Nimbasa")
    rows.first(12).reverse_each { |_go,home| steps<<step.call(home) }
    Q.require!(Q.position==[4041,*start],"wrong final route landing: #{Q.position.inspect} expected #{[4041,*start].inspect}")
    Q.require!(steps.size==26 && steps.all? { |n| n>0 },"missing reciprocal route transfers #{steps.inspect}")
    automatic=Dir.children(slot)
    Q.require!((automatic-%w[Auto\ 1.rxdata Auto\ 2.rxdata Auto\ 3.rxdata]).empty? &&
      automatic.all? { |name| path=File.join(slot,name); File.file?(path) && !File.symlink?(path) },
      "unexpected files in the isolated route profile #{automatic.inspect}")
    File.binwrite(File.join(profile,"proof.txt"),ENV.fetch("BLUE_MAPID_NONCE")+"\n26|2|13|#{steps.sum}")
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaEasternRouteNoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaEasternRouteNoModal)
  PluginManager.runPlugins
  BlueUnovaEasternWalkQA.prove(File.realpath(ENV.fetch("BLUE_MAPID_PROFILE")))
rescue Exception=>e
  File.binwrite(File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"error.txt"),e.full_message)
  warn e.full_message
  exit! 1
end
exit
