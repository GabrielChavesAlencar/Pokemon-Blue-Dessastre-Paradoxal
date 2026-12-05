# QA only: drive the actual regional events on the authenticated Unova overlay.
module BlueUnovaIB02QA
  W = BlueMapIDComposedQA
  TURNS = {2=>:turn_down,4=>:turn_left,6=>:turn_right,8=>:turn_up}.freeze

  def self.qa_index?(index)
    index.is_a?(Hash) && index.keys.sort==@ids && index.size==992 &&
      index[4078]&.parent_id==4002 && index[4047]&.parent_id==4005 &&
      [4018,4040,4066,4067].none? { |id| index.key?(id) } &&
      pbRgssExists?("Data/Map4078.rxdata") && pbRgssExists?("Data/Map4047.rxdata")
  end

  module Replies
    def pbMessage(line, options=nil, *_args)
      BlueUnovaIB02QA.replies(line,options)
    end

    def pbConfirmMessage(_line,*_args)
      true
    end
  end

  def self.replies(line,options)
    raise line.to_s if line.to_s.include?("Viagem cancelada")
    return nil unless options.is_a?(Array)
    keys=BlueRegions.circuit+["HISUI"]
    i=keys.index(@destination)
    W.require!(i && options.size==keys.size+2 &&
               options[i]==_INTL("{1} (viajar)",BlueRegions.info(@destination)["name"]),
               "the physical agent did not offer #{@destination}: #{options.inspect}")
    @choices+=1
    i
  end

  def self.marker(step)
    File.binwrite(File.join(@profile,"stage.txt"),step)
  end

  def self.npc
    agents=$game_map.events.values.select do |e|
      e.trigger==0 && Array(e.list).any? do |cmd|
        cmd.code==355 && cmd.parameters[0].to_s=="BlueRegionTravel.agent(true)"
      end
    end
    unless agents.size==1
      recognized=$game_map.events.values.filter_map do |event|
        next unless event.name.to_s.match?(/agente/i) ||
                    Array(event.list).any? { |c| c.code==355 && c.parameters[0].to_s.include?("BlueRegionTravel") }
        [event.id,event.name,event.trigger,event.x,event.y]
      end
      raise "wrong physical agent count on #{$game_map.map_id}: #{agents.size}; " +
            "region=#{BlueRegions.snapshot&.fetch('current',nil)} expected=#{BlueRegionTravel.agent_map_id(BlueRegions.snapshot&.fetch('current',nil))} " +
            "candidate_events=#{recognized.inspect}"
    end
    agents.fetch(0)
  end

  def self.trip(key, arrival)
    @destination=key
    agent=npc
    choices=[]
    [2,4,6,8].each do |dir|
      dx,dy=W::DIRECTIONS.fetch(dir)
      target=[agent.x-dx,agent.y-dy]
      next unless $game_map.valid?(*target)
      next if $game_map.events.values.any? { |e| [e.x,e.y]==target }
      begin
        choices << [W.path_to(target),dir]
      rescue RuntimeError => e
        raise unless e.message.start_with?("Sem caminho no motor")
      end
    end
    steps,face=choices.reject { |path,_dir| path.empty? }.min_by { |path,_dir| path.length } ||
               choices.min_by { |path,_dir| path.length }
    W.require!(!steps.nil?,"no passable approach to physical agent")
    steps.each { |dir| W.step(dir) }
    $game_player.send(TURNS.fetch(face))
    start=W.position
    W.require!($game_player.check_event_trigger_there([0]),"could not act on the travel event")
    ip=W.start_interpreter(agent.id)
    limit=System.uptime+20
    while ip.running?
      ip.update
      W.require!(System.uptime<limit,"travel event did not finish")
      Graphics.update if ip.running?
    end
    W.require!(W.position[0]==arrival && BlueRegions.snapshot["current"]==key &&
               !$game_temp.player_transferring,"wrong arrival at #{W.position.inspect}")
    [steps.length,start]
  ensure
    @destination=nil
  end

  def self.play
    @profile=File.realpath(ENV.fetch("BLUE_MAPID_PROFILE"))
    saves=File.realpath(File.join(@profile,"saves"))
    nonce=ENV.fetch("BLUE_MAPID_NONCE")
    W.require!(nonce.match?(/\A[0-9a-f]{32}\z/) && Dir.empty?(saves),"not a new scratch profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    marker("initialize native engine")
    Game.initialize
    Game.set_up_system
    cfg=load_data("Data/blue-unova-ib02-agent.cfg")
    @ids=cfg.fetch("ids")
    W.require!(nonce==cfg.fetch("nonce") && qa_index?(load_data("Data/MapInfos.rxdata")),
               "runtime did not observe exact approved Unova IDs")
    $data_system.start_map_id=9077
    $data_system.start_x=19
    $data_system.start_y=17
    Game.start_new
    W.require!(!$DEBUG && W.position==[9077,19,17] && BlueRegionTravel.installed?,
               "wrong clean native Decades origin")
    # Only seed an anonymous traveller and ordinary party for this test; no story flags.
    $PokemonGlobal.blue_regions=BlueRegions.new_state("DECADES")
    $player.party.replace([Pokemon.new(:SQUIRTLE,5)])
    identity=$player.party.first.personalID
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    W.require!(BlueRegionTravel.unova_points.nil? &&
               BlueRegionTravel.destination(BlueRegions.snapshot,"UNOVA").nil? &&
               !BlueRegionTravel.travel("UNOVA",true),
               "old guard or out-of-NPC travel opened the candidate")
    marker("install exact Unova QA guard")
    load "Data/blue-unova-ib02-agent-guard.rb"
    points=BlueRegionTravel.unova_points
    W.require!(points && points.size==2 && points.all? { |p| p[0]==4002 } &&
               points[0].first(3)!=points[1].first(3),"native Nuvema's agent or arrival tile missing")
    BlueRegionTravel.singleton_class.prepend(Replies)
    @choices=0
    marker("walk to Decades agent, choose Unova")
    inbound,origin=trip("UNOVA",4002)
    W.require!(W.position==points.first.first(3) && npc.name=="Agente Regional Unova" &&
               $player.party.map(&:personalID)==[identity] && $player.badge_count.zero?,
               "initial Nuvema arrival, native courier or party differs")
    expected=[["DECADES","UNOVA",9077,4002]]
    W.require!(BlueRegions.snapshot.fetch("travel_history")==expected,"wrong inbound travel history")
    marker("write and reload File A inside this runner")
    slot=SaveData.get_full_path("File A")
    W.require!(File.dirname(File.expand_path(slot)).casecmp?(saves) &&
               !File.exist?(slot) && Game.save("File A",safe:true),"scratch save failed")
    save=SaveData.read_from_file(slot)
    W.require!(SaveData.valid?(save) && save.fetch(:map_factory).map.map_id==4002 &&
               save.fetch(:player).party.map(&:personalID)==[identity],"invalid Nuvema save")
    file=File.binread(slot)
    old_player=$player
    scene.dispose
    scene=nil
    SaveData.mark_values_as_unloaded
    Game.load(save)
    W.require!($scene.is_a?(Scene_Map) && !$player.equal?(old_player) &&
               W.position==points.first.first(3) && $player.save_slot=="File A" &&
               $player.party.map(&:personalID)==[identity] &&
               BlueRegions.snapshot.fetch("travel_history")==expected &&
               File.binread(slot)==file,"Game.load did not preserve Nuvema trip")
    $scene.createSpritesets
    scene=$scene
    Graphics.transition(0)
    $game_system.encounter_disabled=true
    marker("walk to Nuvema agent and return to Decades")
    outbound,_=trip("DECADES",9077)
    expected << ["UNOVA","DECADES",4002,9077]
    state=BlueRegions.snapshot
    W.require!(W.position==origin && state["initial"]=="DECADES" &&
               state.fetch("travel_history")==expected && state["leagues"].empty? &&
               $player.badge_count.zero? && $player.party.map(&:personalID)==[identity] &&
               @choices==2 && inbound+outbound>0,
               "native return, party or travel history differs")
    File.open(File.join(@profile,"agent-proof.txt"),"wbx") do |out|
      out.write([nonce,"9077:4002:9077",inbound+outbound,1,@choices].join(","))
    end
  ensure
    scene.dispose if scene
  end
end

begin
  $DEBUG=false
  MessageTypes.load_default_messages if File.file?("Data/messages_core.dat")
  module BlueUnovaIB02NoModal
    def error(message); raise RuntimeError,message; end
    def pluginErrorMsg(name,script); raise($! || "Plugin failed: #{name}/#{script}"); end
  end
  PluginManager.singleton_class.prepend(BlueUnovaIB02NoModal)
  PluginManager.runPlugins
  BlueUnovaIB02QA.play
rescue Exception => e
  note=([e.class.to_s,e.message]+Array(e.backtrace).first(10)).join("\n")
  path=File.join(ENV.fetch("BLUE_MAPID_PROFILE"),"stage.txt")
  File.open(path,"ab") { |f| f.write("\n"+note) }
  warn note
  exit! 1
end
exit
