# Hosted input driver only. Uses real physical NPCs and normal travel gates.
module BlueUnova992Agent
  W=BlueMapIDComposedQA
  TURNS={2=>:turn_down,4=>:turn_left,6=>:turn_right,8=>:turn_up}.freeze
  module Replies
    def pbMessage(line, options=nil, *_args)
      BlueUnova992Agent.replies(line,options)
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
    File.binwrite(File.join(ENV.fetch("BLUE_UNOVA_WALK_PROFILE"),"stage.txt"),step)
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

  def self.pump_field
    Graphics.update
    Input.update
    $scene.update
  end

  def self.settle_field
    map=$game_map.map_id
    quiet=0
    limit=System.uptime+10
    while quiet<4
      pump_field
      W.require!($game_map.map_id==map && $scene.is_a?(Scene_Map),"pending event left the test town")
      busy=$game_player.moving? || $game_temp.player_transferring || pbMapInterpreterRunning? ||
           $game_map.events.values.any?(&:starting)
      quiet=busy ? 0 : quiet+1
      W.require!(System.uptime<limit,"native entry events did not settle before NPC action")
    end
  end

  def self.trip(key, arrival)
    @destination=key
    settle_field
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
    settle_field
    $game_player.send(TURNS.fetch(face))
    start=W.position
    W.require!($game_player.check_event_trigger_there([0]) && agent.starting,
               "native action did not select the physical travel NPC")
    seen=0
    origin=start.first
    trace=TracePoint.new(:call) do |call|
      next unless call.self.equal?(BlueRegionTravel) && call.method_id==:agent
      ip=pbMapInterpreter
      W.require!(call.binding.local_variable_get(:from_npc) && $game_map.map_id==origin &&
                 ip.instance_variable_get(:@event_id)==agent.id,
                 "travel did not run inside the selected native NPC event")
      seen+=1
    end
    limit=System.uptime+25
    trace.enable do
      until seen==1 && W.position[0]==arrival && !pbMapInterpreterRunning?
        pump_field
        W.require!(System.uptime<limit,
                   "native dispatcher did not finish the requested trip: seen=#{seen}, position=#{W.position.inspect}, " +
                   "interpreter_event=#{pbMapInterpreter.instance_variable_get(:@event_id).inspect}, " +
                   "pending=#{$game_map.events.values.select(&:starting).map(&:id).inspect}")
      end
    end
    W.require!(W.position[0]==arrival && BlueRegions.snapshot["current"]==key &&
               !$game_temp.player_transferring,"wrong arrival at #{W.position.inspect}")
    [steps.length,start]
  ensure
    @destination=nil
  end


  def self.run(saves)
    W.require!(Dir.empty?(saves),"agent fixture needs a new empty save area")
    $data_system.start_map_id,$data_system.start_x,$data_system.start_y=[9077,19,17]
    Game.start_new
    W.require!(W.position==[9077,19,17] && BlueRegionTravel.installed? &&
      BlueRegions.snapshot.values_at("initial","current")==["DECADES","DECADES"],"normal agent policy not enabled")
    # Only seed an ordinary player party, as if a starter had already been obtained.
    # Do not patch any installed destination, availability or transfer methods.
    $player.party.replace([Pokemon.new(:SQUIRTLE,5)])
    identity=$player.party.first.personalID
    $game_system.encounter_disabled=true
    scene=Scene_Map.new
    $scene=scene
    scene.createSpritesets
    Graphics.transition(0)
    points=BlueRegionTravel.unova_points
    W.require!(points && points.length==2 && points.all? { |p| p[0]==4002 } &&
      BlueRegionTravel.destination(BlueRegions.snapshot,"UNOVA")==points.first &&
      !BlueRegionTravel.travel("UNOVA",true),"Unova points or outside-NPC gate invalid")
    BlueRegionTravel.singleton_class.prepend(Replies)
    @choices=0
    marker("agent_from_cherryhill")
    to,_=trip("UNOVA",4002)
    W.require!(W.position==points.first.first(3) && npc.name=="Agente Regional Unova" &&
      $player.party.map(&:personalID)==[identity] && $player.badge_count.zero?, "Unova arrival changed")
    marker("agent_from_nuvema")
    back,_=trip("DECADES",9077)
    history=BlueRegions.snapshot.fetch("travel_history")
    W.require!(to>0 && back>0 && @choices==2 && W.position.first==9077 &&
      BlueRegions.snapshot["current"]=="DECADES" && $player.party.map(&:personalID)==[identity] &&
      history==[["DECADES","UNOVA",9077,4002],["UNOVA","DECADES",4002,9077]] &&
      Dir.empty?(saves),"roundtrip did not keep the player, party, and save scope")
  ensure
    scene.dispose if scene
  end
end
